"""Targeted regression tests for Phase 51B/C/E (Tutor, Capacity, Eligibility & Projectile loop)."""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from intelligence.brain import ask_brain
from intelligence.brain_intents import classify_intent
from intelligence.models import Chunk, Document
from study import engine, journey_v2
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    DailyAvailability,
    Mistake,
    PlanningPreferences,
    Profile,
    Question,
    StudentOnboarding,
)


class Phase51TutorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="t51_u", password="Strong!Password1")
        Profile.objects.create(user=self.user, name="T51", language="Hinglish", minutes=180)
        AccountSecurity.objects.create(user=self.user, preview_enabled=True, email_verified=False)
        self.src = AcademicSource.objects.create(
            code="t51-src",
            category="Original",
            name="Synthetic",
            provider="Orbit",
            reference="t51",
            syllabus="nmc-2026-map2",
        )
        self.c11 = Concept.objects.create(
            code="c1-1",
            subject="Chemistry",
            chapter="Chemical quantities",
            name="Apply laws of chemical combination",
            task="Apply conservation of mass and definite proportions.",
        )
        doc = Document.objects.create(
            workspace="Reviewed",
            code="t51-chem-doc",
            version=1,
            title="Chemical Combination Laws",
            subject="Chemistry",
            topic="Stoichiometry",
            provenance="orbit-draft",
            digest="d" * 64,
            state="pending",
            current=True,
            concept=self.c11,
            source=self.src,
            uploader=self.user,
        )
        Chunk.objects.create(
            document=doc,
            position=0,
            headings=["Definite proportions"],
            digest="c" * 64,
            text=(
                "Status: pending_review | Category: Original Orbit draft | "
                "Law of definite proportions states a pure compound always contains "
                "the same elements in a fixed mass ratio."
            ),
        )
        Question.objects.create(
            code="t51-c11-q1",
            family="t51-c11-f1",
            concept=self.c11,
            purpose="Practice",
            state="Pending",
            demo=False,
            stem="A pure water sample from any source has H:O mass ratio 1:8. Which law is this?",
            options=["Definite proportions", "Multiple proportions", "Avogadro", "Boyle"],
            key=0,
            explanation="A pure compound always has the same elements in a fixed mass ratio.",
            source="orbit-original",
            reference=self.src,
            syllabus="nmc-2026-map2",
        )

    def test_hinglish_definite_proportions_query_never_clarifies(self):
        q = (
            "Meri diagnostic mein law of definite proportions wali mistake kaise fix karun? "
            "Hinglish mein simple example aur ek practice sawaal do."
        )
        intent = classify_intent(q, concept_code="c1-1")
        self.assertEqual(intent.primary, "explain_mistake")
        self.assertFalse(intent.needs_clarification)

        res = ask_brain(self.user, "Preview", q, concept_code="c1-1", language="Hinglish")
        self.assertEqual(res["status"], "ok")
        self.assertIn("definite proportions", res["answer"].lower())
        self.assertIn("t51-c11-q1", res["answer"])
        self.assertNotIn("Status: pending_review", res["answer"])
        self.assertGreaterEqual(len(res["citations"]), 1)
        # Never leak the answer index or solution inside the tutor prompt
        self.assertNotIn("Avogadro", res["answer"])

    def test_explicit_concept_prevents_generic_clarify(self):
        intent = classify_intent("help me please", concept_code="c1-1")
        self.assertEqual(intent.primary, "explain_concept")
        self.assertFalse(intent.needs_clarification)


class Phase51AuthoritativeCapacityTests(TestCase):
    def test_capacity_scenarios_and_master_roadmap_always_agree(self):
        u = User.objects.create_user(username="cap51_u", password="Strong!Password1")
        Profile.objects.create(user=u, name="Cap", language="Hinglish", minutes=240)
        PlanningPreferences.objects.create(
            user=u, weekend_minutes=360, rest_days="Sun", windows="* 17:00-22:30"
        )
        StudentOnboarding.objects.create(
            user=u,
            selected_capacity_hours=4.0,
            rest_days="Sun",
            provisional_exam_date=timezone.localdate() + timedelta(days=30),
        )
        # Add one unavailable override day inside the window
        DailyAvailability.objects.create(
            user=u, date=timezone.localdate() + timedelta(days=3), minutes=0
        )

        auth = journey_v2.compute_authoritative_capacity(u)
        scenarios = journey_v2.compute_capacity_scenarios(
            u,
            None,
            "Demo",
            custom_weekday_hours=4.0,
            custom_weekend_hours=6.0,
            rest_day_names=["Sun"],
        )
        custom = next(s for s in scenarios["scenarios"] if s["label"] == "Custom schedule")
        roadmap = journey_v2.build_master_roadmap_summary(u, None, "Demo")

        self.assertEqual(auth["overrides_applied"], 1)
        self.assertEqual(auth["usable_hours"], custom["usable_hours"])
        self.assertEqual(auth["usable_hours"], roadmap["usable_hours"])
        self.assertEqual(auth["gross_hours"], custom["gross_hours"])


class Phase51ProjectileClosedLoopTests(TestCase):
    def test_retest_falls_back_to_fresh_unseen_practice_without_dead_end(self):
        u = User.objects.create_user(username="proj51_u", password="Strong!Password1")
        Profile.objects.create(user=u, name="Proj", language="Hinglish", minutes=180)
        AccountSecurity.objects.create(user=u, preview_enabled=True, email_verified=False)
        src = AcademicSource.objects.create(
            code="p51-src",
            category="Original",
            name="Synthetic",
            provider="Orbit",
            reference="p51",
            syllabus="nmc-2026-map2",
        )
        c = Concept.objects.create(
            code="p2-3",
            subject="Physics",
            chapter="Kinematics",
            name="Find projectile range for level ground",
            task="Apply R = u² sin(2θ)/g.",
        )
        q_diag = Question.objects.create(
            code="p51-d",
            family="fam-d",
            concept=c,
            purpose="Diagnostic",
            state="Pending",
            demo=False,
            stem="Range at θ = 45°?",
            options=["u²/g", "u²/2g", "2u²/g", "u/g"],
            key=0,
            explanation="sin(90°) = 1 so R = u²/g.",
            source="orbit-original",
            reference=src,
            syllabus="nmc-2026-map2",
        )
        q_retest = Question.objects.create(
            code="p51-r",
            family="fam-r",
            concept=c,
            purpose="Retest",
            state="Pending",
            demo=False,
            stem="Equal ranges occur at complementary angles?",
            options=["θ and 90°-θ", "θ and 45°-θ", "θ and 180°-θ", "None"],
            key=0,
            explanation="sin(2(90-θ)) = sin(2θ).",
            source="orbit-original",
            reference=src,
            syllabus="nmc-2026-map2",
        )
        q_prac = Question.objects.create(
            code="p51-p",
            family="fam-p",
            concept=c,
            purpose="Practice",
            state="Pending",
            demo=False,
            stem="At u=20 m/s, θ=30°, g=10 m/s², find R.",
            options=["34.6 m", "20 m", "40 m", "10 m"],
            key=0,
            explanation="R = 400 * sin(60°) / 10 ≈ 34.6 m.",
            source="orbit-original",
            reference=src,
            syllabus="nmc-2026-map2",
        )
        # 1. Confident wrong answer on Diagnostic
        a1 = Attempt.objects.create(
            user=u,
            workspace="Preview",
            question=q_diag,
            family=q_diag.family,
            answer=1,
            correct=False,
            independent=True,
            confidence="Fully confident",
            submitted=timezone.now() - timedelta(minutes=20),
        )
        m = Mistake.objects.create(origin=a1, status="Correction assigned")
        # 2. Consume the single Retest family (still wrong)
        a2 = Attempt.objects.create(
            user=u,
            workspace="Preview",
            question=q_retest,
            family=q_retest.family,
            target=m,
            answer=1,
            correct=False,
            independent=True,
            confidence="Sure",
            submitted=timezone.now() - timedelta(minutes=10),
        )
        Mistake.objects.create(origin=a2, recurrence_of=m, status="Linked miss")

        # 3. Queue MUST serve the unseen independent Practice family (NO dead end!)
        rows = [r for r in engine.queue(u, "Preview") if r["concept"].pk == "p2-3"]
        self.assertEqual(len(rows), 1)
        self.assertIsNotNone(rows[0]["question"])
        self.assertEqual(rows[0]["question"].pk, q_prac.pk)
        self.assertIn("fresh unseen practice family", rows[0]["reason"])
