"""Tests for Phase 51F Full-Length Timed NEET Mock Engine."""

from __future__ import annotations

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from study.mock_engine import (
    MockExamState,
    assemble_mock_questions,
    palette_summary,
    record_answer,
    submit_and_analyze_mock,
)
from study.models import AcademicSource, Concept, Question


class MockEngineTests(TestCase):
    def setUp(self):
        self.src = AcademicSource.objects.create(
            code="m51f-src",
            category="Original",
            name="Synthetic",
            provider="Orbit",
            reference="m51f",
            syllabus="nmc-2026-map2",
        )
        self.c_p = Concept.objects.create(code="mp1", subject="Physics", chapter="Ch", name="P1", task="T")
        self.c_c = Concept.objects.create(code="mc1", subject="Chemistry", chapter="Ch", name="C1", task="T")
        self.c_b = Concept.objects.create(code="mb1", subject="Biology", chapter="Ch", name="B1", task="T")
        self.qs = []
        for idx, (conc, subj) in enumerate([(self.c_p, "P"), (self.c_c, "C"), (self.c_b, "B")]):
            q = Question.objects.create(
                code=f"m51f-{subj}-{idx}",
                family=f"m51f-fam-{subj}-{idx}",
                concept=conc,
                purpose="Practice",
                state="Pending",
                demo=False,
                difficulty="Medium",
                stem=f"Mock stem {subj} {idx}",
                options=["A", "B", "C", "D"],
                key=idx % 4,
                explanation="Verified step-by-step explanation.",
                source="m51f",
                reference=self.src,
                syllabus="nmc-2026-map2",
            )
            self.qs.append(q)

    def test_full_mock_lifecycle_anti_leakage_timer_and_scoring(self):
        built = assemble_mock_questions("chapter_test_15", "Preview")
        self.assertEqual(built["selected_count"], 3)
        self.assertEqual(built["shortfalls"]["total"], 12)
        self.assertTrue(built["separate_from_diagnostics"])

        now_ts = timezone.now()
        state = MockExamState(
            exam_id="mock-1",
            blueprint_key="chapter_test_15",
            workspace="Preview",
            question_ids=[q.pk for q in self.qs],
            started_at=now_ts,
            duration_minutes=18,
            marking={"correct": 4, "wrong": -1, "blank": 0},
        )
        # Active answers: Q0 correct, Q1 wrong (high confidence), Q2 unanswered & marked
        r0 = record_answer(state, self.qs[0].pk, self.qs[0].key, confidence="Sure", at=now_ts + timedelta(minutes=1))
        self.assertTrue(r0["accepted"])
        self.assertFalse(r0["solution_revealed"])

        wrong_opt = (self.qs[1].key + 1) % 4
        record_answer(state, self.qs[1].pk, wrong_opt, confidence="Fully confident", mark_review=True, at=now_ts + timedelta(minutes=2))
        record_answer(state, self.qs[2].pk, None, mark_review=True, at=now_ts + timedelta(minutes=3))

        # Timer expiry blocks further changes!
        expired = record_answer(state, self.qs[2].pk, 0, at=now_ts + timedelta(minutes=19))
        self.assertFalse(expired["accepted"])
        self.assertEqual(expired["reason"], "timer_expired_submit_required")

        # Palette statuses accurate
        pal = {p["question_id"]: p["status"] for p in palette_summary(state)}
        self.assertEqual(pal[self.qs[0].pk], "answered")
        self.assertEqual(pal[self.qs[1].pk], "answered_and_marked")
        self.assertEqual(pal[self.qs[2].pk], "marked_for_review")

        # Submission computes +4 / -1 / 0 = 3/12, accuracy 50%, high-confidence miss flagged!
        res = submit_and_analyze_mock(state, self.qs, at=now_ts + timedelta(minutes=18))
        self.assertEqual(res["total_score"], 3)
        self.assertEqual(res["max_score"], 12)
        self.assertEqual(res["correct"], 1)
        self.assertEqual(res["wrong"], 1)
        self.assertEqual(res["blank"], 1)
        self.assertEqual(res["accuracy_pct"], 50.0)
        self.assertEqual(res["high_confidence_wrong_concepts"], ["mc1"])
        self.assertEqual(res["corrective_roadmap"][0]["concept_id"], "mc1")
        self.assertTrue(res["separate_from_diagnostics"])

        # Double submission rejected
        with self.assertRaises(ValueError):
            submit_and_analyze_mock(state, self.qs)
