"""Correctness regressions with disposable fixtures and no provider network."""

import json
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from study import imports
from study.content import inventory
from study.models import AcademicSource, Attempt, Mistake, Question
from study.test_diagnostics import DiagnosticFixture

from .academic_schema import build_pack
from .academic_tools import (
    analyse_mock_test,
    get_revision_schedule,
    get_student_mistakes,
    search_academic_content,
    search_formulas,
)
from .documents import provenance_matches
from .historical_pipeline import (
    backtest_concept_priority,
    deduplicate_historical_questions,
    resolve_effective_answer_keys,
    score_optional_section,
    score_response_with_key,
)
from .numerical_10k import PROMPTS, verify
from .orbit10k import SOURCE, check_associations, import_pack, map_identifier
from .providers import VECTOR, VECTOR2, Failure


class HistoricalCorrections(TestCase):
    def test_keys_are_paper_scoped_and_latest_authority_wins(self):
        base = dict(exam_id="synthetic", question_number=1, language="English")
        keys = [
            dict(
                base,
                paper_code="A",
                status="dropped",
                revision_number=1,
                accepted_answers=[],
            ),
            dict(
                base,
                paper_code="A",
                status="revised",
                revision_number=2,
                accepted_answers=["C"],
            ),
            dict(
                base,
                paper_code="B",
                status="official",
                revision_number=1,
                accepted_answers=["B"],
            ),
        ]
        resolved = resolve_effective_answer_keys(keys)
        self.assertEqual(len(resolved), 2)
        self.assertEqual(
            resolved[("synthetic", "A", "English", 1)]["accepted_answers"], ["C"]
        )
        self.assertIsNone(
            score_response_with_key(
                "A", {"status": "provisional", "accepted_answers": ["A"]}
            )["marks"]
        )
        self.assertIsNone(score_response_with_key(None, {"status": "dropped"})["marks"])
        self.assertEqual(
            score_optional_section(
                [("A", {"status": "official", "accepted_answers": ["A"]})] * 2,
                attempt_limit=1,
                correct_marks=4,
                wrong_marks=-1,
                dropped_marks=0,
            )["status"],
            "section_rule_required",
        )

    def test_cross_year_identity_and_holdout_overlap(self):
        rows = [
            dict(
                historical_question_id=str(y),
                exam_id=f"s{y}",
                year=y,
                concept_id="x",
                stem="Same",
                options=["a", "b"],
            )
            for y in (2024, 2025)
        ]
        result = deduplicate_historical_questions(rows)
        self.assertEqual(result["unique_questions"], 1)
        self.assertEqual(result["items"][0]["linked_years"], [2024, 2025])
        self.assertEqual(len(result["items"][0]["occurrences"]), 2)
        data = [
            dict(year=y, concept_id="x", data_origin="synthetic", family_id="same")
            for y in (2024, 2025)
        ]
        with self.assertRaises(ValueError):
            backtest_concept_priority(data, train_until_year=2024, test_years=[2024])
        self.assertEqual(
            backtest_concept_priority(data, train_until_year=2024, test_years=[2025])[
                "status"
            ],
            "insufficient_data",
        )

    def test_independent_numeric_expected_and_wrong_key(self):
        row = dict(
            family_candidate="orb10-n01",
            question=PROMPTS["orb10-n01"].format(a=4, b=5)
            + " Select the closest value.",
            options=["20", "5", "9", "40"],
            correct_index_zero_based=0,
        )
        self.assertEqual(verify(row)["status"], "independently_verified")
        self.assertEqual(
            verify(row | {"correct_index_zero_based": 1})["status"], "incorrect_answer"
        )
        self.assertEqual(
            verify(row | {"question": "Different problem"})["status"],
            "unsupported_template",
        )

    def test_mapping_never_crosses_subject_or_unit(self):
        group = dict(id="custom", subject="Physics", unit="P1", topic="Units")
        note = dict(id="custom.1", term="Convert SI units", association="conversion")
        catalog = [
            dict(
                subject="Chemistry",
                unit="p1",
                name="Convert SI units",
                description="",
                concept="wrong",
                placement="p1-1",
            )
        ]
        self.assertEqual(
            map_identifier(note, group, catalog)["classification"], "Unmapped"
        )
        self.assertEqual(
            check_associations(
                dict(
                    concept_ids=["n"],
                    item_type="recall",
                    question="Which option best matches “definition”?",
                    options=["term", "two", "three", "four"],
                    correct_index_zero_based=0,
                ),
                {"n": ("term", "definition")},
            ),
            "consistent",
        )

    def test_embedding_and_provenance_version_boundaries(self):
        self.assertNotEqual(VECTOR.version, "1")
        self.assertNotEqual(VECTOR2.version, "2")
        expected = dict(
            source="source",
            reference="ref",
            placement={"a": 1},
            syllabus_version="v",
            concept_origin_version="v",
            reused_from_demo=False,
        )
        self.assertTrue(provenance_matches(expected, expected))
        self.assertFalse(provenance_matches({"source": "source"}, expected))

    def test_premise_correction_requires_supporting_relation(self):
        from .mentor_validate import detect_false_premise

        query = "Why does current decrease when voltage doubles?"
        self.assertIsNone(
            detect_false_premise(query, ["Voltage is measured in volts."])
        )
        self.assertIn(
            "does not decrease",
            detect_false_premise(
                query,
                [
                    "At constant resistance, current increases proportionally with voltage."
                ],
            ),
        )


@override_settings(ORBIT_ENV="test", ORBIT_AI_MODE="off", ORBIT_AI_STOP=True)
class AcademicAndImportCorrections(DiagnosticFixture, TestCase):
    def test_local_staging_dashboard_aggregate_permission(self):
        import tempfile
        from pathlib import Path

        from django.contrib.auth.models import User

        from .qi_views import staged_inventory_summary

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / ".audit/phase5e1/reports/summary.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps(
                    dict(
                        records=2,
                        structural_valid=2,
                        importable=1,
                        status={"Quarantined": 1},
                        source_families=1,
                        mapping={"High-confidence candidate": 1},
                        numerical={"independently_verified": 1},
                        private_answer="should-never-be-displayed",
                    )
                )
            )
            with self.settings(BASE_DIR=root, ORBIT_ENV="local"):
                staff = User.objects.create_user("no-review-permission", is_staff=True)
                self.assertIsNone(staged_inventory_summary(staff))
                self.client.force_login(self.staff)
                response = self.client.get("/qi/")
                self.assertContains(response, "Orbit 10K staging")
                self.assertNotContains(response, "should-never-be-displayed")

    def test_tools_use_actual_models_and_assessment_guard(self):
        question = Question.objects.filter(state="Demo").first()
        attempt = Attempt.objects.create(
            user=self.u,
            question=question,
            family=question.family,
            workspace="Demo",
            submitted=timezone.now(),
        )
        Mistake.objects.create(origin=attempt)
        actual = get_student_mistakes(self.u, "Demo")
        self.assertEqual(len(actual["mistakes"]), 1)
        self.assertEqual(get_student_mistakes(self.u, "Reviewed")["mistakes"], [])
        self.assertEqual(analyse_mock_test(self.u, "Reviewed")["submitted_attempts"], 0)
        schedule = get_revision_schedule(self.u, "Demo")
        self.assertIn("due_count", schedule)
        other = (
            Question.objects.filter(state="Demo")
            .exclude(family=question.family)
            .first()
        )
        Attempt.objects.create(
            user=self.u, question=other, family=other.family, workspace="Demo"
        )
        for tool in (search_academic_content, search_formulas):
            with self.assertRaisesRegex(Failure, "assessment"):
                tool(self.u, "Demo", "voltage")

    def test_import_rollback_and_interrupted_repeat(self):
        AcademicSource.objects.create(
            code=SOURCE,
            category="AI candidate",
            name="Draft",
            provider="Orbit",
            reference="Synthetic",
            syllabus="demo-v1",
            can_import=True,
            can_store=True,
        )

        def rec(code, stem):
            return dict(
                code=code,
                family="orbit10-family",
                concept="ohm",
                purpose="Guided",
                stem=stem,
                a="1",
                b="2",
                c="3",
                d="4",
                answer="A",
                explanation="Synthetic",
                reference=SOURCE,
                source="Synthetic candidate",
                difficulty="Unknown",
                language="English",
                authoring="AI",
                review_state="pending_review",
            )

        items = [
            rec("orbit10-test-a", "Synthetic current A?"),
            rec("orbit10-test-b", "Synthetic current B?"),
        ]
        bad = build_pack(
            "question", "bad", [items[0], items[1] | {"concept": "absent"}]
        )
        with self.assertRaises(ValidationError):
            import_pack(bad)
        self.assertFalse(Question.objects.filter(reference_id=SOURCE).exists())
        pack = build_pack("question", "good", items)
        actual = imports.commit
        calls = [0]

        def interrupt(*args, **kwargs):
            calls[0] += 1
            if calls[0] == 2:
                raise RuntimeError("interrupted")
            return actual(*args, **kwargs)

        with patch("intelligence.orbit10k.BATCH_SIZE", 1):
            with patch("intelligence.orbit10k.imports.commit", side_effect=interrupt):
                with self.assertRaises(RuntimeError):
                    import_pack(pack)
            self.assertEqual(Question.objects.filter(reference_id=SOURCE).count(), 1)
            result = import_pack(pack)
            self.assertEqual(result["rows"], 2)
            self.assertEqual(import_pack(pack)["rows"], 2)
        self.assertEqual(
            Question.objects.filter(
                reference_id=SOURCE, state="Pending", purpose="Guided"
            ).count(),
            2,
        )
        self.assertFalse(inventory("Reviewed").filter(reference_id=SOURCE).exists())
        from study.content import gate

        candidate = Question.objects.get(code="orbit10-test-a")
        candidate.purpose = "Practice"
        with self.assertRaisesRegex(ValidationError, "guided practice only"):
            gate(candidate)
        candidate.code = "p5e-gap-example"
        with self.assertRaisesRegex(ValidationError, "Coverage placeholders"):
            gate(candidate)
