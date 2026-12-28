"""Tests for Option A (question connection & predictor), Option B (review sheet), and Option C (PYQ bulk importer)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from intelligence.brain import ask_brain
from intelligence.brain_tools import TOOL_REGISTRY, execute_tool
from intelligence.pyq_bulk_importer import (
    load_pyq_records,
    process_pyq_batch,
    validate_pyq_record,
)
from intelligence.question_predictor import (
    build_graph_summary,
    build_question_connection,
    classify_question_type,
    recommend_next_question_type,
)
from study.models import (
    AcademicSource,
    Attempt,
    Concept,
    Dependency,
    Profile,
    Question,
    SyllabusNode,
    SyllabusVersion,
)

User = get_user_model()


class QuestionTypeClassificationTests(TestCase):
    def test_classifies_all_core_neet_types(self):
        self.assertEqual(
            classify_question_type(
                "Assertion (A): Resistance rises with temperature. Reason (R): ..."
            )["question_type"],
            "assertion_reason",
        )
        self.assertEqual(
            classify_question_type(
                "Statement I: ATP is energy currency. Statement II: Mitochondria make ATP."
            )["question_type"],
            "statement_based",
        )
        self.assertEqual(
            classify_question_type(
                "Match List-I with List-II and choose the correct option."
            )["question_type"],
            "match_following",
        )
        self.assertEqual(
            classify_question_type("In the graph shown below, slope represents:")[
                "question_type"
            ],
            "graph_diagram",
        )
        self.assertEqual(
            classify_question_type("Arrange in the correct sequence of mitosis.")[
                "question_type"
            ],
            "process_sequence",
        )
        self.assertEqual(
            classify_question_type("Calculate the current for 12 V across 4 ohm.")[
                "question_type"
            ],
            "numerical",
        )
        self.assertEqual(
            classify_question_type("Which statement is NOT true about enzymes?")[
                "question_type"
            ],
            "misconception_trap",
        )
        self.assertEqual(
            classify_question_type("What is the SI unit of electric charge?")[
                "question_type"
            ],
            "conceptual",
        )


class QuestionPredictorAndConnectionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("qp_stu", password="x")
        cls.other = User.objects.create_user("qp_other", password="x")
        cls.staff = User.objects.create_user("qp_staff", password="x", is_staff=True)
        Profile.objects.get_or_create(user=cls.student)
        Profile.objects.get_or_create(user=cls.other)
        cls.src = AcademicSource.objects.create(
            code="src-qp-demo",
            category="Demo",
            syllabus="demo-v1",
            name="QP Demo Source",
            provider="Orbit",
            reference="synthetic-qp",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=False,
        )
        cls.c_base = Concept.objects.create(
            code="qp-base",
            subject="Physics",
            chapter="DC circuits",
            name="Charge & current",
            version="demo-v1",
        )
        cls.c_ohm = Concept.objects.create(
            code="qp-ohm",
            subject="Physics",
            chapter="DC circuits",
            name="Ohm's law",
            version="demo-v1",
        )
        cls.sv = SyllabusVersion.objects.create(
            code="qp-syl-v1",
            year=2026,
            state="Draft",
            title="QP Synthetic Syllabus",
            organization="Orbit Test",
            url="https://example.invalid/syllabus",
        )
        n_subj = SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-phy",
            name="Physics",
            kind="Subject",
            subject="Physics",
        )
        n_unit = SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-u1",
            name="Electricity",
            kind="Unit",
            parent=n_subj,
            subject="Physics",
        )
        n_chap = SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-ch1",
            name="DC circuits",
            kind="Chapter",
            parent=n_unit,
            subject="Physics",
            grade="12",
        )
        n_top = SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-t1",
            name="Ohm",
            kind="Topic",
            parent=n_chap,
            subject="Physics",
            grade="12",
        )
        SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-n-base",
            name="Charge & current",
            kind="Concept",
            parent=n_top,
            subject="Physics",
            grade="12",
            concept=cls.c_base,
        )
        SyllabusNode.objects.create(
            version=cls.sv,
            code="qp-n-ohm",
            name="Ohm's law",
            kind="Concept",
            parent=n_top,
            subject="Physics",
            grade="12",
            concept=cls.c_ohm,
        )
        Dependency.objects.create(
            version=cls.sv,
            source=cls.c_base,
            target=cls.c_ohm,
            kind="Required",
            rationale="Synthetic prerequisite edge for QP test.",
            review="Candidate",
        )
        cls.qs = []
        for idx, (stem, skill) in enumerate(
            [
                ("Calculate the current for 6 V across 2 ohm.", "calculation"),
                ("Calculate the resistance for 10 V and 2 A.", "calculation"),
                ("Which statement is NOT true for an ohmic conductor?", "conceptual"),
                ("What is the SI unit of electrical resistance?", "direct recall"),
            ]
        ):
            cls.qs.append(
                Question.objects.create(
                    code=f"qp-q{idx}",
                    family=f"qp-f{idx}",
                    version=1,
                    purpose="Diagnostic",
                    state="Demo",
                    demo=True,
                    source="Synthetic QP",
                    reference=cls.src,
                    concept=cls.c_ohm,
                    stem=stem,
                    options=["A", "B", "C", "D"],
                    key=1,
                    explanation="Demo explanation",
                    skill=skill,
                )
            )

    def test_connection_node_is_honest_about_pyqs_and_hides_staff_pending_packs(self):
        student_node = build_question_connection(
            self.qs[0], include_staff_pending=False
        )
        self.assertEqual(student_node["question_type"], "numerical")
        self.assertEqual(student_node["pyq_slot"]["status"], "no_authorized_pyq")
        self.assertIsNone(student_node["pyq_slot"]["chapter_weightage"])
        self.assertEqual(student_node["pyq_slot"]["matched_pyqs"], [])
        self.assertEqual(len(student_node["prerequisites"]), 1)
        self.assertEqual(student_node["formulas"], [])
        self.assertEqual(student_node["misconceptions"], [])

        summary = build_graph_summary(self.student, "Demo", concept_id="qp-ohm")
        self.assertFalse(summary["staff_pending_included"])
        self.assertEqual(summary["authorized_pyqs_linked"], 0)
        self.assertEqual(summary["returned_nodes"], 4)

    def test_predictor_insufficient_evidence_and_owner_isolation(self):
        res = recommend_next_question_type(self.student, "Demo")
        self.assertEqual(res["status"], "insufficient_evidence")
        self.assertEqual(res["purpose"], "Diagnostic")
        self.assertIsNone(res["pyq_signal"])
        self.assertIsNone(res["chapter_weightage"])
        self.assertIsNone(res["predicted_exam_probability"])

    def test_predictor_high_confidence_wrong_numerical(self):
        now = timezone.now()
        for q, ok, conf in [
            (self.qs[0], False, "Fully confident"),
            (self.qs[1], True, "Fully confident"),
            (self.qs[2], True, "Fully confident"),
        ]:
            Attempt.objects.create(
                user=self.student,
                workspace="Demo",
                question=q,
                family=q.family,
                answer=1 if ok else 0,
                correct=ok,
                confidence=conf,
                submitted=now,
            )
        res = recommend_next_question_type(self.student, "Demo")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["recommended_question_type"], "numerical")
        self.assertEqual(res["purpose"], "Corrective")
        self.assertEqual(res["target_concept"], "qp-ohm")
        self.assertIsNone(res["pyq_signal"])

        # Other student remains completely isolated
        other_res = recommend_next_question_type(self.other, "Demo")
        self.assertEqual(other_res["status"], "insufficient_evidence")

    def test_predictor_low_confidence_correct_triggers_retest(self):
        now = timezone.now()
        for q, ok, conf in [
            (self.qs[0], True, "Unsure"),
            (self.qs[1], True, "Fully confident"),
            (self.qs[2], True, "Fully confident"),
        ]:
            Attempt.objects.create(
                user=self.student,
                workspace="Demo",
                question=q,
                family=q.family,
                answer=1,
                correct=ok,
                confidence=conf,
                submitted=now,
            )
        res = recommend_next_question_type(self.student, "Demo")
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["purpose"], "Retest")
        self.assertEqual(res["recommended_question_type"], "assertion_reason")

    def test_predictor_reviewed_workspace_blocked_without_approvals(self):
        res = recommend_next_question_type(self.student, "Reviewed")
        self.assertEqual(res["status"], "blocked_pending_review")
        self.assertIsNone(res["recommended_question_type"])

    @override_settings(ORBIT_AI_MODE="off", ORBIT_AI_STOP="1")
    def test_brain_registers_and_runs_predict_next_question_type(self):
        self.assertIn("predict_next_question_type", TOOL_REGISTRY)
        self.assertGreaterEqual(len(TOOL_REGISTRY), 20)
        out = execute_tool(self.student, "Demo", "predict_next_question_type", {})
        self.assertEqual(out["tool"], "predict_next_question_type")
        self.assertEqual(out["data_class"], "private")
        brain_res = ask_brain(self.student, "Demo", "What should I study today?")
        self.assertIn(
            "predict_next_question_type",
            brain_res["audit_summary"]["tools_executed"],
        )
        self.assertIsNotNone(brain_res["next_question_type"])
        self.assertIsNone(brain_res["next_question_type"]["chapter_weightage"])


class BiologyReviewSheetTests(TestCase):
    def test_review_sheet_contains_all_250_claims_and_zero_fake_approvals(self):
        sheet = Path(settings.BASE_DIR) / "docs/BIOLOGY_250_CLAIM_REVIEW_SHEET.md"
        if not sheet.is_file():
            self.skipTest("Review sheet not generated in this environment")
        text = sheet.read_text(encoding="utf-8")
        self.assertIn("0 / 250 claims verified", text)
        self.assertEqual(text.count("[ ] Verified / [ ] Reject"), 250)
        self.assertNotIn("[x] Verified", text)
        self.assertNotIn("{'id':", text)


class PyqBulkImporterTests(TestCase):
    @staticmethod
    def _valid_record(**overrides):
        rec = {
            "rights_verified": True,
            "source_code": "nta-verified-test",
            "permission_ref": "NTA-LTR-TEST-001",
            "year": 2024,
            "session": "NEET UG 2024",
            "paper_code": "Q1",
            "language": "English",
            "question_no": 12,
            "stem": "Calculate the current for 10 V across 5 ohm.",
            "options": ["1 A", "2 A", "3 A", "4 A"],
            "official_key": "A",
            "revised_key": "B",
            "concept_id": "ohm-pyq-test",
            "explanation": "I = V/R = 2 A.",
        }
        rec.update(overrides)
        return rec

    def test_refuses_records_missing_rights_verification(self):
        bad = self._valid_record(rights_verified=False, permission_ref="")
        v = validate_pyq_record(bad, index=0)
        self.assertFalse(v["valid"])
        self.assertIn("rights_verified_required", v["errors"])
        self.assertIn("missing_permission_ref", v["errors"])

        with self.assertRaises(PermissionError):
            process_pyq_batch([bad], apply=True, rights_confirmed=True)

    def test_revised_key_and_dry_run_command(self):
        rec = self._valid_record()
        v = validate_pyq_record(rec, index=0)
        self.assertTrue(v["valid"])
        self.assertEqual(v["resolved_key"], 1)  # revised_key 'B' supersedes 'A'
        self.assertEqual(v["key_status"], "revised_key_applied")
        self.assertEqual(v["question_type"], "numerical")

        dup_report = process_pyq_batch([rec, rec], apply=False)
        self.assertEqual(dup_report["accepted_count"], 1)
        self.assertEqual(dup_report["duplicates_in_batch"], 1)
        self.assertEqual(dup_report["imported_count"], 0)

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample_pyq.json"
            p.write_text(json.dumps({"records": [rec]}), encoding="utf-8")
            self.assertEqual(len(load_pyq_records(p)), 1)
            # Apply without confirmation flag MUST fail closed
            with self.assertRaises(CommandError):
                call_command("import_authorized_pyqs", str(p), "--apply")
            # Dry-run succeeds with 0 DB writes
            before = Question.objects.count()
            call_command("import_authorized_pyqs", str(p))
            self.assertEqual(Question.objects.count(), before)

    def test_apply_requires_verified_academic_source_and_stays_pending(self):
        Concept.objects.create(
            code="ohm-pyq-test",
            subject="Physics",
            chapter="DC circuits",
            name="Ohm Test",
            version="demo-v1",
        )
        rec = self._valid_record()
        # Verify pre-2016 AIPMT support (2005-2012, up to 240 Qs)
        aipmt = self._valid_record(
            year=2009,
            session="AIPMT 2009",
            question_no=210,
            official_key="C",
            revised_key=None,
        )
        va = validate_pyq_record(aipmt, index=1)
        self.assertTrue(va["valid"])
        self.assertEqual(va["exam_family"], "AIPMT")
        self.assertEqual(va["resolved_key"], 2)
        # No AcademicSource yet -> must refuse!
        with self.assertRaises(PermissionError):
            process_pyq_batch([rec], apply=True, rights_confirmed=True)

        AcademicSource.objects.create(
            code="nta-verified-test",
            category="Official paper",
            name="Synthetic Verified NTA Test Source",
            provider="NTA",
            reference="synthetic-test",
            year=2024,
            syllabus="pyq-authorized",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=True,
            checked=timezone.localdate(),
        )
        rep = process_pyq_batch(
            [rec], apply=True, rights_confirmed=True, operator="test"
        )
        self.assertEqual(rep["imported_count"], 1)
        q = Question.objects.get(code="pyq-2024-q1-q12")
        self.assertEqual(q.state, "Pending")
        self.assertEqual(q.key, 1)
        self.assertEqual(q.skill, "numerical")
