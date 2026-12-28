"""Regression tests for Phase 5D.3: provenance fix, canonical JSON schema,
historical analytics guard, unified AI tool contract, bilingual retrieval,
formula search, and pending lesson ingestion guardrails.
"""

import json
import pathlib
import tempfile
from datetime import date
from io import StringIO

from django.contrib.auth.models import Permission, User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from intelligence import (
    academic_schema,
    academic_tools,
    documents,
    exam_analytics,
    retrieval,
)
from intelligence.models import Chunk, Document
from intelligence.providers import Failure, terms
from study import mastery, syllabus
from study.models import (
    AcademicSource,
    Concept,
    DiagnosticPolicy,
    Question,
    SyllabusNode,
)


class Phase5D3Tests(TestCase):
    def setUp(self):
        self.uploader = User.objects.create_user("u_5d3", is_staff=True)
        self.uploader.user_permissions.add(
            *Permission.objects.filter(
                codename__in=[
                    "add_document",
                    "add_embedding",
                    "view_question",
                    "add_question",
                ]
            )
        )
        self.reviewer = User.objects.create_user("r_5d3", is_staff=True)
        self.reviewer.user_permissions.add(
            *Permission.objects.filter(
                codename__in=["review_document", "view_document"]
            )
        )
        self.student = User.objects.create_user("s_5d3")

        # Seed demo ohm/mole/cell so nmc-2026.json reuse=yes works identically to personal DB
        self.ohm = Concept.objects.create(
            code="ohm",
            subject="Physics",
            name="Ohm's law",
            version="demo-v1",
            task="Apply Ohm's law",
        )
        Concept.objects.create(
            code="mole",
            subject="Chemistry",
            name="Molar mass",
            version="demo-v1",
            task="Calculate moles",
        )
        Concept.objects.create(
            code="cell",
            subject="Biology",
            name="Organelle functions",
            version="demo-v1",
            task="Match organelles",
        )
        raw = pathlib.Path("examples/syllabus/nmc-2026.json").read_bytes()
        self.ver, _, _ = syllabus.load(syllabus.parse("nmc-2026.json", raw), "test")

    def test_reused_demo_v1_concept_provenance_fix(self):
        # Historical concept.version stays 'demo-v1'
        self.ohm.refresh_from_db()
        self.assertEqual(self.ohm.version, "demo-v1")

        src = AcademicSource.objects.create(
            code="orig-5d3",
            category="Original",
            name="Orbit Original",
            provider="Orbit",
            reference="Orbit Original 5D.3",
            syllabus=self.ver.pk,
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=date.today(),
        )
        # While syllabus is Draft/unreviewed, Reviewed provenance MUST still fail closed
        with self.assertRaises(Failure):
            documents.provenance(src, self.ohm, None, mastery.catalog("Reviewed"))

        # Once syllabus + placement are genuinely Reviewed, reused ohm passes WITHOUT mutating demo-v1
        SyllabusNode.objects.filter(version=self.ver).update(review="Reviewed")
        self.ver.state = "Official"
        self.ver.checked = date.today()
        self.ver.reviewer = "r_5d3"
        self.ver.save()

        prov = documents.provenance(src, self.ohm, None, mastery.catalog("Reviewed"))
        self.assertTrue(prov["reused_from_demo"])
        self.assertEqual(prov["concept_origin_version"], "demo-v1")
        self.assertEqual(prov["syllabus_version"], self.ver.pk)
        self.ohm.refresh_from_db()
        self.assertEqual(self.ohm.version, "demo-v1")

        # Full ingest -> pending invisible -> dual review -> approved visible
        DiagnosticPolicy.objects.create(version="p5d3-rev", academic_ready=True)
        doc = documents.ingest(
            self.uploader,
            src,
            self.ohm,
            code="ohm-rev-test",
            title="Ohm Test Doc",
            filename="ohm.md",
            data=b"# Ohm's Law\n\nAt constant temperature V = IR and resistance is measured in ohms.",
        )
        self.assertEqual(doc.state, "pending")
        self.assertEqual(documents.scope_docs("Reviewed", pk=doc.pk), [])
        documents.review(self.reviewer, doc, "approved", "verified independently")
        self.assertEqual(len(documents.scope_docs("Reviewed", pk=doc.pk)), 1)

        # A historical staging snapshot must be reissued through canonical
        # ingestion before independent review; never replace the old snapshot.
        import tempfile
        from io import StringIO

        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "lessons.json"
            path.write_text(
                json.dumps(
                    academic_schema.build_pack(
                        "lesson",
                        "reissue-fixture",
                        [
                            dict(
                                code="ohm-reissue",
                                concept_id="ohm",
                                subject="Physics",
                                title="Synthetic lesson",
                                language="English",
                                body_markdown="# Relation\n\nFor constant resistance, voltage equals current times resistance.",
                                source_code=src.pk,
                                review_state="pending_review",
                            )
                        ],
                    )
                )
            )
            call_command(
                "ingest_pending_lessons",
                path,
                uploader=self.uploader.username,
                stdout=StringIO(),
            )
            old = Document.objects.get(code="ohm-reissue")
            with self.assertRaises(Failure):
                documents.review(self.reviewer, old, "approved", "fixture")
            call_command(
                "ingest_pending_lessons",
                path,
                uploader=self.uploader.username,
                prepare_review=True,
                stdout=StringIO(),
            )
            old.refresh_from_db()
            new = Document.objects.get(code="ohm-reissue", current=True)
            self.assertFalse(old.current)
            self.assertEqual(new.version, 2)
            self.assertEqual(new.state, "pending")
            documents.review(
                self.reviewer, new, "approved", "fixture independent review"
            )
            self.assertEqual(len(documents.scope_docs("Reviewed", pk=new.pk)), 1)

        # Source pointing to demo-v1 must STILL be rejected for Reviewed Original docs
        bad_src = AcademicSource.objects.create(
            code="bad-demo-ref",
            category="Original",
            name="Bad",
            provider="Orbit",
            reference="Bad",
            syllabus="demo-v1",
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=date.today(),
        )
        with self.assertRaises(Failure):
            documents.provenance(bad_src, self.ohm, None, mastery.catalog("Reviewed"))

    def test_canonical_json_schema_round_trip_and_checksum(self):
        pack = academic_schema.build_pack(
            "formula",
            "test-formulas",
            [
                {
                    "id": "f1",
                    "concept_id": "ohm",
                    "subject": "Physics",
                    "name": "Ohm",
                    "expression": "V = IR",
                    "variables": {"V": "Voltage", "I": "Current", "R": "Resistance"},
                }
            ],
        )
        verified = academic_schema.verify_pack(pack)
        self.assertEqual(len(verified), 1)
        tampered = json.loads(json.dumps(pack))
        tampered["records"][0]["expression"] = "V = I + R"
        with self.assertRaises(academic_schema.SchemaValidationError):
            academic_schema.verify_pack(tampered)

        with self.assertRaises(academic_schema.SchemaValidationError):
            academic_schema.validate_record(
                "question",
                {
                    "code": "bad1",
                    "family": "bad1",
                    "concept": "ohm",
                    "purpose": "Practice",
                    "stem": "Q?",
                    "a": "1",
                    "b": "1",
                    "c": "2",
                    "d": "3",
                    "answer": "A",
                    "explanation": "dup",
                    "reference": "src",
                },
            )

    def test_historical_analytics_marks_synthetic_origin(self):
        exams = [
            {
                "exam_id": "S1",
                "exam": "SYN",
                "year": 2025,
                "session": "S",
                "paper_code": "A",
                "language": "English",
                "rights_status": "synthetic",
                "data_origin": "synthetic",
            },
            {
                "exam_id": "S2",
                "exam": "SYN",
                "year": 2026,
                "session": "S",
                "paper_code": "A",
                "language": "English",
                "rights_status": "synthetic",
                "data_origin": "synthetic",
            },
        ]
        keys = [
            {
                "key_id": "K1",
                "exam_id": "S1",
                "question_number": 1,
                "status": "official",
                "accepted_answers": ["A"],
                "concept_id": "ohm",
                "subject": "Physics",
                "question_type": "Numerical",
                "data_origin": "synthetic",
            },
            {
                "key_id": "K2",
                "exam_id": "S2",
                "question_number": 1,
                "status": "dropped",
                "accepted_answers": [],
                "concept_id": "ohm",
                "subject": "Physics",
                "question_type": "Numerical",
                "data_origin": "synthetic",
            },
        ]
        res = exam_analytics.analyse_exam_patterns(exams, keys)
        self.assertTrue(res["synthetic_warning"])
        self.assertEqual(res["data_origin"], "synthetic")
        self.assertEqual(res["repeated_concept_patterns"][0]["concept_id"], "ohm")
        self.assertEqual(res["answer_key_status_distribution"]["dropped"], 1)

        empty = exam_analytics.analyse_exam_patterns([], [])
        self.assertEqual(empty["status"], "no_data")

    def test_unified_ai_tool_contract_and_guards(self):
        self.assertEqual(len(academic_tools.TOOL_REGISTRY), 12)
        c = academic_tools.get_concept("ohm", syllabus_version=self.ver.pk)
        self.assertEqual(c["origin_version"], "demo-v1")
        self.assertEqual(c["syllabus_version"], self.ver.pk)

        pyq = academic_tools.search_pyqs(concept_id="ohm")
        self.assertEqual(pyq["status"], "unavailable_rights_pending")
        self.assertEqual(pyq["count"], 0)

        prereq_rev = academic_tools.get_prerequisites("ohm", workspace="Reviewed")
        self.assertEqual(prereq_rev["candidates"], [])

        sel = academic_tools.select_questions(self.student, "Demo", "ohm")
        self.assertNotIn("key", sel)
        self.assertNotIn("answer_key", sel)

        # Active assessment must block select_questions
        demo_src = AcademicSource.objects.create(
            code="d-src-5d3",
            category="Demo",
            name="Demo Src",
            provider="Orbit",
            reference="Demo Ref",
            syllabus="demo-v1",
            can_import=True,
            can_store=True,
        )
        q = Question.objects.create(
            code="t_act",
            family="t_act",
            concept=self.ohm,
            purpose="Diagnostic",
            stem="S",
            options=["1", "2", "3", "4"],
            key=0,
            explanation="E",
            reference=demo_src,
            source="Demo",
            syllabus="demo-v1",
            state="Demo",
            demo=True,
        )
        self.student.attempt_set.create(
            question=q,
            family="t_act",
            workspace="Demo",
            option_order=[0, 1, 2, 3],
        )
        with self.assertRaises(Failure):
            academic_tools.select_questions(self.student, "Demo", "ohm")

    def test_bilingual_terms_and_formula_search(self):
        self.assertIn("resistance", terms("प्रतिरोध resistor"))
        self.assertIn("mitochondrion", terms("माइटोकॉन्ड्रिया mitochondria"))
        self.assertIn("current", terms("विद्युतधारा ampere"))

        SyllabusNode.objects.filter(version=self.ver).update(review="Reviewed")
        self.ver.state = "Official"
        self.ver.checked = date.today()
        self.ver.reviewer = "r_5d3"
        self.ver.save()
        DiagnosticPolicy.objects.create(version="p5d3-f", academic_ready=True)
        src = AcademicSource.objects.create(
            code="orig-f",
            category="Original",
            name="Orig",
            provider="Orbit",
            reference="Ref",
            syllabus=self.ver.pk,
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=date.today(),
        )
        with override_settings(
            ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
        ):
            doc = documents.ingest(
                self.uploader,
                src,
                self.ohm,
                code="ohm-formula",
                title="Ohm Formulas",
                filename="f.md",
                data=b"# Ohm Law\n\nFormula: $V = IR$ and electrical power $P = I^2R$.",
            )
            documents.review(self.reviewer, doc, "approved", "ok")
            retrieval.index_document(self.uploader, doc)
            hits = retrieval.search_formulas(self.student, "Reviewed", "ohm power")
            self.assertEqual([h.document.code for h in hits], ["ohm-formula"])

    def test_staff_command_refuses_student_elevation(self):
        out = StringIO()
        call_command("setup_academic_staff", role="groups-only", stdout=out)
        self.assertIn("content_uploader", out.getvalue())
        with self.assertRaises(CommandError):
            call_command(
                "setup_academic_staff", role="uploader", username="s_5d3", stdout=out
            )
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_staff)

    def test_ingest_pending_lessons_blocks_openstax_and_ingests_original(self):
        AcademicSource.objects.create(
            code="orbit-original-drafts",
            category="AI candidate",
            name="Orig Drafts",
            provider="Orbit",
            reference="Orig",
            syllabus=self.ver.pk,
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=False,
        )
        with tempfile.TemporaryDirectory() as td:
            bad = pathlib.Path(td) / "bad.json"
            bad.write_text(
                json.dumps(
                    academic_schema.build_pack(
                        "lesson",
                        "bad",
                        [
                            {
                                "code": "os-x",
                                "concept_id": "ohm",
                                "subject": "Physics",
                                "title": "Bad",
                                "language": "English",
                                "body_markdown": "x",
                                "source_code": "openstax-physics-2e",
                                "review_state": "pending_review",
                            }
                        ],
                    )
                )
            )
            with self.assertRaises(CommandError):
                call_command(
                    "ingest_pending_lessons", bad, uploader="u_5d3", stdout=StringIO()
                )

            good = pathlib.Path(td) / "good.json"
            good.write_text(
                json.dumps(
                    academic_schema.build_pack(
                        "lesson",
                        "good",
                        [
                            {
                                "code": "ohm-p",
                                "concept_id": "ohm",
                                "subject": "Physics",
                                "title": "Ohm Pending",
                                "language": "English",
                                "body_markdown": "# Ohm\n\nAt constant temperature $V = IR$.",
                                "source_code": "orbit-original-drafts",
                                "review_state": "pending_review",
                            }
                        ],
                    )
                )
            )
            call_command(
                "ingest_pending_lessons", good, uploader="u_5d3", stdout=StringIO()
            )
            self.assertEqual(Document.objects.filter(state="pending").count(), 1)
            self.assertEqual(Chunk.objects.count(), 1)
            self.assertEqual(documents.scope_docs("Reviewed"), [])
