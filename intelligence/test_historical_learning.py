"""Mandatory Phase 48.5 Addendum Decision Acceptance Tests.

Compares Student A (weak foundation, low confidence=20%) vs Student B (strong foundation,
high confidence=88%) on the EXACT same canonical concept, verifying:
- Distinct stage-aware learning/assessment sequences
- No challenging PYQs assigned to weak Student A
- Reserve protection & seen-family/solution blocking
- Mistake-driven corrective guided practice -> fresh unseen retest (no unverified causality)
- Strictly bounded historical planner factor (<= 0.15)
- Distinct mock provenance & blocking fake authentic PYQ mocks
- Historical profile confirmed vs inferred separation & zero future probability claims
- AI Brain tool integration & authorization scoping
"""

from __future__ import annotations

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from intelligence import brain_tools
from intelligence import historical_learning as hl
from study.models import (
    AcademicSource,
    Attempt,
    Concept,
    Mistake,
    Profile,
    Question,
)
from study.preview import set_preview_access


class HistoricalDecisionAcceptanceTests(TestCase):
    def setUp(self):
        self.student_a = User.objects.create_user("student_a_weak", password="pw-long-enough-123")
        Profile.objects.create(user=self.student_a, name="Student A", minutes=90)
        set_preview_access(self.student_a, enabled=True)

        self.student_b = User.objects.create_user("student_b_strong", password="pw-long-enough-123")
        Profile.objects.create(user=self.student_b, name="Student B", minutes=90)
        set_preview_access(self.student_b, enabled=True)

        self.plain_user = User.objects.create_user("student_plain", password="pw-long-enough-123")
        Profile.objects.create(user=self.plain_user, name="Plain Student", minutes=60)

        self.concept = Concept.objects.create(
            code="p1-1",
            subject="Physics",
            chapter="Measurement",
            name="Convert SI units",
            version="nmc-2026-map2",
            task="Check units carefully",
        )
        self.src = AcademicSource.objects.create(
            code="orbit-hl-test",
            category="AI candidate",
            name="HL Test Source",
            provider="Orbit",
            reference="internal://hl-test",
            syllabus="nmc-2026-map2",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=False,
        )
        self.qs = {}
        specs = [
            ("hl-g1", "fam-hl-g1", "Guided", "Easy", False, "Guided unit conversion example stem for testing."),
            ("hl-g2", "fam-hl-g2", "Guided", "Easy", False, "Second guided SI conversion practice question stem."),
            ("hl-d1", "fam-hl-d1", "Diagnostic", "Easy", False, "Easy independent diagnostic SI unit conversion stem."),
            ("hl-p1", "fam-hl-p1", "Practice", "Medium", False, "Medium standard NEET-style unit analysis question."),
            ("hl-p2", "fam-hl-p2", "Practice", "Medium", False, "Second medium standard NEET-style dimensional question."),
            ("hl-h1", "fam-hl-h1", "Practice", "Hard", False, "Match List I with List II: hard SI dimensional analysis."),
            ("hl-r1", "fam-hl-r1", "Retest", "Medium", False, "Fresh retest question for SI units independent check."),
            ("hl-t1", "fam-hl-t1", "Retention", "Hard", False, "Statement I: delayed retention SI unit verification."),
            ("hl-m1", "fam-hl-m1", "Mock", "Hard", True, "Reserved mock question that must never leak to practice."),
        ]
        for code, fam, purpose, diff, resv, stem in specs:
            self.qs[code] = Question.objects.create(
                code=code,
                family=fam,
                version=1,
                purpose=purpose,
                state="Pending",
                demo=False,
                authoring="AI",
                concept=self.concept,
                reference=self.src,
                source="internal://hl-test",
                syllabus="nmc-2026-map2",
                stem=stem,
                options=["A valid", "B valid", "C valid", "D valid"],
                key=0,
                explanation="Option A follows dimensional homogeneity directly.",
                difficulty=diff,
                reserved=resv,
                shuffle_safe=True,
                fingerprint=f"fp-{code}",
                shape=f"sh-{code}",
            )

        # Student A: 2 independent misses + open mistake
        a1 = Attempt.objects.create(
            user=self.student_a, workspace="Preview", question=self.qs["hl-d1"], family="fam-hl-d1",
            answer=1, correct=False, independent=True, confidence="Fully confident", submitted=timezone.now(),
        )
        Attempt.objects.create(
            user=self.student_a, workspace="Preview", question=self.qs["hl-p1"], family="fam-hl-p1",
            answer=1, correct=False, independent=True, confidence="Unsure", submitted=timezone.now(),
        )
        Mistake.objects.create(origin=a1, status="Correction assigned")

        # Student B: 2 independent hits + 0 mistakes
        Attempt.objects.create(
            user=self.student_b, workspace="Preview", question=self.qs["hl-d1"], family="fam-hl-d1",
            answer=0, correct=True, independent=True, confidence="Fully confident", submitted=timezone.now(),
        )
        Attempt.objects.create(
            user=self.student_b, workspace="Preview", question=self.qs["hl-p1"], family="fam-hl-p1",
            answer=0, correct=True, independent=True, confidence="Fully confident", submitted=timezone.now(),
        )

    def test_student_a_vs_student_b_distinct_decisions(self):
        rec_a = hl.recommend_learning_action(self.student_a, "p1-1", "Preview", confidence_pct=20)
        rec_b = hl.recommend_learning_action(self.student_b, "p1-1", "Preview", confidence_pct=88)

        # Student A -> foundation_recovery, no challenging PYQs, starts with Guided Easy!
        self.assertEqual(rec_a["stage"], "foundation_recovery")
        self.assertFalse(rec_a["allow_challenging_pyq"])
        self.assertIn("guided_practice", rec_a["recommended_sequence"])
        self.assertIn("prerequisite_check", rec_a["recommended_sequence"])
        self.assertTrue(all(c["code"] != "hl-m1" for c in rec_a["selected_candidates"]))  # Mock reserve protected!
        self.assertTrue(all(c["family"] not in ("fam-hl-d1", "fam-hl-p1") for c in rec_a["selected_candidates"]))  # Seen families blocked!
        self.assertEqual(rec_a["selected_candidates"][0]["purpose"], "Guided")

        # Student B -> mastery_extension, advances to Hard original + structured formats + retention!
        self.assertEqual(rec_b["stage"], "mastery_extension")
        self.assertFalse(rec_b["allow_challenging_pyq"])  # Official NTA keys=0 still blocks PYQs!
        self.assertIn("challenging_original", rec_b["recommended_sequence"])
        self.assertIn("delayed_retention_check", rec_b["recommended_sequence"])
        self.assertTrue(all(c["code"] != "hl-m1" for c in rec_b["selected_candidates"]))  # Mock reserve protected!
        self.assertEqual(rec_b["selected_candidates"][0]["difficulty"], "Hard")

    def test_mistake_recovery_and_bounded_planner(self):
        m = Mistake.objects.get(origin__user=self.student_a)
        mr = hl.build_mistake_response(self.student_a, "p1-1", "Preview", mistake_id=m.pk)
        self.assertIn("do NOT assert", mr["causality_note"])
        self.assertTrue(len(mr["corrective_guided_practice"]) >= 1)
        self.assertTrue(len(mr["fresh_independent_retest"]) >= 1)
        # Fresh retest must exclude the seen wrong attempt family!
        self.assertTrue(all(c["family"] not in ("fam-hl-d1", "fam-hl-p1") for c in mr["fresh_independent_retest"]))

        # Planner historical bonus is strictly capped <= 0.15
        p_weak = hl.rank_planner_priority(
            concept_id="p1-1", weakness_score=1.0, prerequisite_importance=0.9,
            retention_due=True, remaining_syllabus_factor=0.8,
        )
        p_strong = hl.rank_planner_priority(
            concept_id="p1-1", weakness_score=0.0, prerequisite_importance=0.1,
            retention_due=False, remaining_syllabus_factor=0.2,
        )
        self.assertLessEqual(p_weak["bounded_historical_bonus"], 0.15)
        self.assertGreater(p_weak["priority_score"], p_strong["priority_score"])

    def test_mock_provenance_and_authorized_pyq_gate(self):
        blocked = hl.build_mock_blueprint("authorized_historical", user=self.student_b, workspace="Preview")
        self.assertEqual(blocked["status"], "blocked_rights_and_official_keys")
        self.assertEqual(blocked["questions"], [])

        informed = hl.build_mock_blueprint(
            "historical_pattern_informed_original", user=self.student_b, workspace="Preview", count=4
        )
        self.assertFalse(informed["is_authentic_pyq"])
        self.assertEqual(informed["status"], "ok")
        self.assertIn("NOT actual PYQs", informed["label"])

    def test_profile_auth_scoping_and_brain_tools(self):
        unauth = hl.get_concept_historical_profile("p1-1", authorized=False)
        self.assertEqual(unauth["historical_question_refs"], [])
        self.assertFalse(unauth["rights_verified"])

        t_prof = brain_tools._t_get_historical_learning_profile(self.student_a, "Preview", concept_id="p1-1")
        self.assertEqual(t_prof["status"], "ok")
        self.assertIn("NOT a probability", t_prof["future_probability_disclaimer"])

        t_rec = brain_tools._t_recommend_historical_study_action(
            self.student_a, "Preview", concept_id="p1-1", confidence_pct=20
        )
        self.assertEqual(t_rec["stage"], "foundation_recovery")

    def test_cognitive_demand_comparison_and_content_feedback(self):
        cmp_easy = hl.compare_cognitive_demand(self.qs["hl-g1"], "p1-1")
        cmp_hard = hl.compare_cognitive_demand(self.qs["hl-h1"], "p1-1")
        self.assertFalse(cmp_easy["empirically_calibrated"])
        self.assertGreater(cmp_hard["question_reasoning_steps_est"], cmp_easy["question_reasoning_steps_est"])

        fb = hl.content_quality_feedback()
        self.assertIn("format_comparison", fb)
        self.assertIn("recommendations", fb)
