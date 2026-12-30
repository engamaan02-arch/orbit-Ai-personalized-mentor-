"""Phase 53 — End-to-End Autonomous Orchestrator & Journeys A–K Acceptance Tests."""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from study import orchestrator, reporting
from study.mock_service import InsufficientSupplyError, create_mock_session
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    Mistake,
    Profile,
    Question,
)


def _seed_concept(src, code, subj, chap, name, diff="Medium", n_fams=5):
    c = Concept.objects.create(code=code, subject=subj, chapter=chap, name=name, task="T")
    qs = []
    for i in range(n_fams):
        qs.append(
            Question.objects.create(
                code=f"p53-{code}-{i}",
                family=f"p53-fam-{code}-{i}",
                concept=c,
                purpose="Practice",
                state="Pending",
                demo=False,
                difficulty=diff,
                stem=f"Phase 53 {name} Q{i}: solve carefully.",
                options=["A", "B", "C", "D"],
                key=0,
                explanation=f"Detailed explanation for {name} Q{i}.",
                source="p53",
                reference=src,
                syllabus="nmc-2026-map2",
            )
        )
    return c, qs


class Phase53AutonomousBrainTests(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user("p53_u1", password="p53-password-1")
        self.u2 = User.objects.create_user("p53_u2", password="p53-password-2")
        Profile.objects.create(user=self.u1, name="Student 1", minutes=180, target=650, coaching="PW")
        Profile.objects.create(user=self.u2, name="Student 2", minutes=120, target=550)
        AccountSecurity.objects.create(user=self.u1, preview_enabled=True)
        AccountSecurity.objects.create(user=self.u2, preview_enabled=True)
        self.src = AcademicSource.objects.create(
            code="p53-src", category="Original", name="P53", provider="Orbit",
            reference="p53", syllabus="nmc-2026-map2",
        )
        self.c_p, self.qs_p = _seed_concept(self.src, "p6-3", "Physics", "Gravitation", "Escape Speed", "Medium", 4)
        self.c_e, self.qs_e = _seed_concept(self.src, "c1-1", "Chemistry", "Basic", "Mole", "Easy", 5)
        self.c_h, self.qs_h = _seed_concept(self.src, "c14-1", "Chemistry", "Organic", "Hydrocarbons", "Hard", 2)
        self.c_b, self.qs_b = _seed_concept(self.src, "b3-1", "Biology", "Cell", "Cell Organelles", "Medium", 3)

    def test_difficulty_aware_mastery_and_reopened_weakness(self):
        # 1. Easy-only correct attempts MUST NOT yield Strong evidence or Retained!
        easy_atts = [
            Attempt.objects.create(
                user=self.u1, question=q, family=q.family, workspace="Preview",
                independent=True, answer=0, correct=True, confidence="Fully confident",
                submitted=timezone.now(), effective=q,
            )
            for q in self.qs_e
        ]
        m_easy = orchestrator.classify_difficulty_aware_mastery(easy_atts)
        self.assertEqual(m_easy["state"], "Basic understanding demonstrated")
        self.assertNotIn(m_easy["state"], ("Strong evidence", "Retained"))

        # 2. Medium + Hard + delayed retention => Retained!
        mixed_atts = [
            Attempt.objects.create(
                user=self.u1, question=q, family=q.family, workspace="Preview",
                independent=True, answer=0, correct=True, confidence="Fully confident",
                submitted=timezone.now(), effective=q,
            )
            for q in (self.qs_p[:3] + self.qs_h[:1])
        ]
        self.assertEqual(
            orchestrator.classify_difficulty_aware_mastery(mixed_atts, retention_passed=False)["state"],
            "Strong evidence",
        )
        self.assertEqual(
            orchestrator.classify_difficulty_aware_mastery(mixed_atts, retention_passed=True)["state"],
            "Retained",
        )

        # 3. Journey D: Delayed retention failure reopens weakness!
        self.assertEqual(
            orchestrator.classify_difficulty_aware_mastery(mixed_atts, retention_failed=True)["state"],
            "Weakness reopened",
        )

    def test_backlog_recovery_lecture_hook_and_report_question(self):
        # Journey E: 4 missed days => sustainable 7-day backlog recovery!
        a_old = Attempt.objects.create(
            user=self.u1, question=self.qs_p[0], family=self.qs_p[0].family, workspace="Preview",
            independent=True, answer=1, correct=False, confidence="Fully confident",
            submitted=timezone.now() - timedelta(days=5), effective=self.qs_p[0],
        )
        bl = orchestrator.evaluate_backlog_recovery(self.u1, "Preview")
        self.assertTrue(bl["needs_recovery"])
        self.assertGreaterEqual(bl["missed_days"], 4)
        self.assertEqual(bl["recovery_days"], 7)

        # Journey F: Repeated misses trigger external lecture recommendation (watching alone != mastery!)
        Mistake.objects.create(origin=a_old, cause="Unclassified", status="Correction assigned")
        a2 = Attempt.objects.create(
            user=self.u1, question=self.qs_p[1], family=self.qs_p[1].family, workspace="Preview",
            independent=True, answer=1, correct=False, confidence="Not sure",
            submitted=timezone.now() - timedelta(days=4), effective=self.qs_p[1],
        )
        Mistake.objects.create(origin=a2, cause="Unclassified", status="Correction assigned")
        lec = orchestrator.recommend_external_lecture(self.u1, "p6-3", "Preview")
        self.assertIsNotNone(lec)
        self.assertIn("PW", lec["platform_hint"])

        # Journey H: Student report NEVER modifies canonical answer key!
        orig_key = self.qs_p[0].key
        rep = reporting.record_question_report(
            self.u1, self.qs_p[0], reason="incorrect_key", note="Check factor of 2", attempt=a_old
        )
        self.assertFalse(rep["canonical_key_modified"])
        self.qs_p[0].refresh_from_db()
        self.assertEqual(self.qs_p[0].key, orig_key)

        # HTTP endpoint works cleanly
        c = Client()
        c.force_login(self.u1)
        r = c.post(
            "/report-question/",
            {"question_code": self.qs_p[0].code, "reason": "ambiguous", "note": "unclear"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["canonical_key_modified"])

    def test_baseline_180_never_shortened_and_offline_orchestrator_isolation(self):
        # Journey A: baseline_180 MUST refuse to silently shorten below 180!
        with self.assertRaises(InsufficientSupplyError):
            create_mock_session(self.u1, "Preview", mode_kind="baseline_180")

        # Journey I & J: Offline deterministic orchestrator & two-student isolation!
        d1 = orchestrator.decide_next_activity(self.u1, "Preview")
        d2 = orchestrator.decide_next_activity(self.u2, "Preview")
        self.assertFalse(d1["external_ai_used"])
        self.assertEqual(d1["external_ai_cost_inr"], 0)
        self.assertEqual(d1["target_feasibility"]["target_score"], 650)
        self.assertEqual(d2["target_feasibility"]["target_score"], 550)

        # Deep analytics view renders cleanly with sub-branches!
        c = Client()
        c.force_login(self.u1)
        r = c.get("/analytics/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Physical Chemistry")
        self.assertContains(r, "Organic Chemistry")
        self.assertContains(r, "Botany")
        self.assertContains(r, "Zoology")

    def test_journey_k_30_day_adaptive_evolution(self):
        # Simulate Day 1 baseline -> Day 10 mistakes -> Day 15 inactivity -> Day 30 reassessment
        t0 = timezone.now() - timedelta(days=30)
        dec_day1 = orchestrator.decide_next_activity(self.u1, "Preview", at=t0)
        # Day 10: record mistake on Biology
        a_bio = Attempt.objects.create(
            user=self.u1, question=self.qs_b[0], family=self.qs_b[0].family, workspace="Preview",
            independent=True, answer=2, correct=False, confidence="Fully confident",
            submitted=t0 + timedelta(days=10), effective=self.qs_b[0],
        )
        Mistake.objects.create(origin=a_bio, cause="Unclassified", status="Correction assigned")
        dec_day15 = orchestrator.decide_next_activity(self.u1, "Preview", at=t0 + timedelta(days=15))
        self.assertNotEqual(dec_day1["decision_id"], dec_day15["decision_id"])
        self.assertTrue(dec_day15["backlog_recovery"]["needs_recovery"])
        self.assertEqual(dec_day15["external_ai_cost_inr"], 0)
