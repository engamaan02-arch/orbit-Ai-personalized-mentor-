"""Tests proving decoupled aggregate historical intelligence & autonomous post-mock feedback loop."""

from __future__ import annotations

from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from intelligence.historical_learning import (
    bounded_aggregate_weight,
    get_aggregate_format_distribution,
    get_concept_historical_profile,
)
from study import engine, journey_v2, planner
from study.mock_service import (
    create_mock_session,
    finalize_mock_session,
    mock_hub_context,
    save_mock_response,
)
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    Mistake,
    Profile,
    Question,
)


class DecoupledHistoricalAndFeedbackTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("fb_u1", password="strong-password-1")
        Profile.objects.create(user=self.user, name="FB Student", minutes=120)
        AccountSecurity.objects.create(user=self.user, preview_enabled=True)
        self.src = AcademicSource.objects.create(
            code="fb-src",
            category="Original",
            name="Synthetic FB",
            provider="Orbit",
            reference="fb",
            syllabus="nmc-2026-map2",
        )
        self.c_a = Concept.objects.create(
            code="ohm", subject="Physics", chapter="Current Electricity", name="Ohm's Law", task="T"
        )
        self.c_b = Concept.objects.create(
            code="mole", subject="Chemistry", chapter="Stoichiometry", name="Mole Concept", task="T"
        )
        # Create one Practice + one fresh Retest family per concept (Demo workspace for engine.queue contract!)
        self.q_a_p = Question.objects.create(
            code="fb-a-p", family="fb-fam-a-p", concept=self.c_a, purpose="Practice",
            state="Demo", demo=True, difficulty="Medium", stem="Ohm practice",
            options=["1", "2", "3", "4"], key=0, explanation="V=IR", source="fb",
            reference=self.src, syllabus="nmc-2026-map2",
        )
        self.q_a_r = Question.objects.create(
            code="fb-a-r", family="fb-fam-a-r", concept=self.c_a, purpose="Retest",
            state="Demo", demo=True, difficulty="Medium", stem="Ohm retest",
            options=["1", "2", "3", "4"], key=1, explanation="V=IR fresh", source="fb",
            reference=self.src, syllabus="nmc-2026-map2",
        )
        self.q_b_p = Question.objects.create(
            code="fb-b-p", family="fb-fam-b-p", concept=self.c_b, purpose="Practice",
            state="Demo", demo=True, difficulty="Medium", stem="Mole practice",
            options=["1", "2", "3", "4"], key=0, explanation="n=m/M", source="fb",
            reference=self.src, syllabus="nmc-2026-map2",
        )
        # Pending mirrors for Preview mock hub test
        Question.objects.create(
            code="fb-pend-1", family="fb-pfam-1", concept=self.c_a, purpose="Practice",
            state="Pending", demo=False, difficulty="Medium", stem="Pending Q1",
            options=["1", "2", "3", "4"], key=0, explanation="Exp 1", source="fb",
            reference=self.src, syllabus="nmc-2026-map2",
        )

    def test_01_aggregate_historical_works_with_zero_playable_pyqs(self):
        # Strictly ZERO playable historical PYQ rows in DB!
        self.assertEqual(
            Question.objects.filter(reference__category__in=("Historical", "PYQ", "Official paper")).count(),
            0,
        )
        fmt = get_aggregate_format_distribution()
        self.assertTrue(fmt["decoupled_from_pyq_playability"])
        self.assertFalse(fmt["rights_verified"])
        if fmt["available"]:
            self.assertEqual(fmt["sample_questions"], 2959)
            self.assertEqual(fmt["distinct_sessions"], 17)

        # Unauthorized aggregate profile NEVER leaks historical_question_refs!
        prof = get_concept_historical_profile("ohm", authorized=False)
        self.assertEqual(prof["historical_question_refs"], [])
        self.assertFalse(prof["rights_verified"])

        # Bounded tie-break shifts measurably (cap <= 0.15)
        with patch("intelligence.historical_learning.get_concept_historical_profile", return_value={"observed_appearance_count": 0, "sessions_containing_concept": 0, "future_probability_disclaimer": "d"}):
            w0 = bounded_aggregate_weight("ohm")
        with patch("intelligence.historical_learning.get_concept_historical_profile", return_value={"observed_appearance_count": 10, "sessions_containing_concept": 6, "future_probability_disclaimer": "d"}):
            w10 = bounded_aggregate_weight("ohm")
        self.assertEqual(w0["weight"], 0.0)
        self.assertGreater(w10["weight"], w0["weight"])
        self.assertLessEqual(w10["weight"], 0.15)

        # Planner applies historical_meta ONCE (no double-counting!) and respects tie-break
        pref = planner.PlanningPreferences(user=self.user)
        rules = planner.PlanningPolicy(version="t").rules
        with patch(
            "intelligence.historical_learning.bounded_aggregate_weight",
            side_effect=lambda cid, cap=0.15: {
                "concept_id": cid,
                "weight": 0.12 if cid == "ohm" else 0.0,
                "cap": 0.15,
                "observed_appearance_count": 8 if cid == "ohm" else 0,
                "source": "aggregate_historical_non_playable",
                "decoupled_from_pyq_playability": True,
            },
        ):
            tasks, _ = planner.candidates(self.user, "Demo", None, rules, pref)
        by_code = {}
        for t in tasks:
            by_code.setdefault(t["code"], t)
        if "ohm" in by_code and "mole" in by_code:
            self.assertEqual(by_code["ohm"]["historical_meta"]["weight"], 0.12)
            self.assertEqual(by_code["mole"]["historical_meta"]["weight"], 0.0)
            self.assertLessEqual(by_code["ohm"]["historical_meta"]["weight"], 0.15)

        # Roadmap & Mock Hub both expose decoupled aggregate metadata
        rm = journey_v2.build_master_roadmap_summary(self.user, None, "Preview")
        self.assertTrue(rm["historical_intelligence"]["decoupled_from_pyq_playability"])
        self.assertTrue(rm["historical_intelligence"]["no_double_counting"])

        hub = mock_hub_context(self.user, "Preview")
        self.assertTrue(hub["historical_format_reference"]["decoupled_from_pyq_playability"])

    def test_02_autonomous_feedback_loop_after_mock_submission(self):
        # Before mock: ohm has NO open mistake / Retest required
        q_before = {r["concept"].code: r for r in engine.queue(self.user, "Demo")}
        self.assertNotEqual(q_before["ohm"]["mode"], "Retest")

        # Run a custom timed mock on ohm (Demo pool) and deliberately miss with high confidence!
        sess = create_mock_session(
            self.user, "Demo", mode_kind="custom", concept_ids=["ohm"], question_count=1, duration_minutes=10
        )
        it = sess.items.get(position=1)
        wrong_disp = it.option_order.index((it.key_snapshot + 1) % 4)
        save_mock_response(
            self.user, sess.public_id, 1, selected_display=wrong_disp, confidence="Fully confident", delta_seconds=15
        )
        snap = finalize_mock_session(self.user, sess.public_id, reason="manual")
        self.assertEqual(snap["total_score"], -1)
        self.assertEqual(snap["mistakes_created"], 1)
        self.assertEqual(Attempt.objects.filter(user=self.user, workspace="Demo").count(), 1)
        self.assertEqual(Mistake.objects.filter(origin__user=self.user, origin__workspace="Demo").count(), 1)
        self.assertTrue(snap["historical_format_reference"]["decoupled_from_pyq_playability"])
        self.assertTrue(snap["proposed_plan_update"]["requires_student_confirmation"])
        self.assertEqual(snap["proposed_plan_update"]["next_url"], "/brain/?concept=ohm")
        self.assertGreater(snap["proposed_plan_update"]["total_minutes"], 0)

        # After mock: engine.queue IMMEDIATELY switches ohm to corrective Retest using fresh unseen family!
        q_after = {r["concept"].code: r for r in engine.queue(self.user, "Demo")}
        self.assertEqual(q_after["ohm"]["mode"], "Retest")
        self.assertIsNotNone(q_after["ohm"]["question"])
        self.assertNotEqual(q_after["ohm"]["question"].family, it.family_snapshot)
