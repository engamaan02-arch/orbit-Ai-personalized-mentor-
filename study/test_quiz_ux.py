"""Regression tests for one-click quiz submit (no confirm dialog) and read-only previous question view."""

from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from study import diagnostics as dx
from study.models import (
    AcademicSource,
    Attempt,
    Concept,
    DiagnosticItem,
    DiagnosticSession,
    Profile,
    Question,
)

User = get_user_model()


class QuizSubmitAndPreviousQuestionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("qa_quiz", password="pw")
        self.other = User.objects.create_user("other_quiz", password="pw")
        Profile.objects.create(user=self.user, name="QA Quiz", minutes=120, target=600)
        Profile.objects.create(user=self.other, name="Other Quiz", minutes=120, target=600)
        self.src = AcademicSource.objects.create(
            code="syn-quiz-src",
            category="Demo",
            name="Synthetic Quiz Source",
            provider="Orbit",
            reference="SYN-QUIZ",
            syllabus="demo-v1",
        )
        self.concept = Concept.objects.create(
            code="c-quiz",
            subject="Chemistry",
            chapter="Chemical Bonding",
            name="Bond Order",
            task="Review MOT bond order.",
        )
        self.q1 = Question.objects.create(
            code="q-quiz-1",
            family="fam-quiz-1",
            concept=self.concept,
            reference=self.src,
            state="Demo",
            authoring="Demo",
            demo=True,
            purpose="Diagnostic",
            difficulty="Easy",
            stem="Bond order of a species with 10 bonding and 4 antibonding electrons?",
            options=["1", "2", "3", "2.5"],
            key=2,
            explanation="SECRET_EXPLANATION_Q1_DO_NOT_LEAK",
            source="demo",
            syllabus="demo-v1",
        )
        self.q2 = Question.objects.create(
            code="q-quiz-2",
            family="fam-quiz-2",
            concept=self.concept,
            reference=self.src,
            state="Demo",
            authoring="Demo",
            demo=True,
            purpose="Diagnostic",
            difficulty="Easy",
            stem="Bond order of He2?",
            options=["0", "0.5", "1", "2"],
            key=0,
            explanation="SECRET_EXPLANATION_Q2_DO_NOT_LEAK",
            source="demo",
            syllabus="demo-v1",
        )
        cfg = dx.policy() | {
            "scope": dx.scope("Demo", None),
            "ready": False,
            "foundations": [],
            "confidence": {},
            "chapter_confidence": {},
            "dependencies": {},
        }
        self.session = DiagnosticSession.objects.create(
            user=self.user,
            workspace="Demo",
            state="Running",
            stage=1,
            config=cfg,
        )
        self.a1 = Attempt.objects.create(
            user=self.user,
            question=self.q1,
            family=self.q1.family,
            workspace="Demo",
            answer=1,
            confidence="Unsure",
            submitted=timezone.now(),
            correct=False,
            independent=True,
        )
        self.i1 = DiagnosticItem.objects.create(
            session=self.session,
            attempt=self.a1,
            stage=1,
            position=1,
            selection={"reason": "test", "skill": "Concept", "codes": [], "probe_for": None},
            original={"answer": 1, "correct": False},
        )
        self.a2 = Attempt.objects.create(
            user=self.user,
            question=self.q2,
            family=self.q2.family,
            workspace="Demo",
            independent=True,
        )
        self.i2 = DiagnosticItem.objects.create(
            session=self.session,
            attempt=self.a2,
            stage=1,
            position=2,
            selection={"reason": "test", "skill": "Concept", "codes": [], "probe_for": None},
        )

    def test_quiz_js_has_no_confirm_popup_and_keeps_beforeunload(self):
        js = (Path(settings.BASE_DIR) / "study" / "static" / "quiz.js").read_text()
        self.assertNotIn("confirm(", js)
        self.assertIn("beforeunload", js)
        self.assertIn("pageshow", js)

    def test_q2_links_to_editable_prev_without_answer_leakage(self):
        from study.models import LearningEvent, Mistake

        self.client.force_login(self.user)
        Mistake.objects.create(origin=self.a1, status="Correction assigned")
        r2 = self.client.get(reverse("quiz", args=[self.a2.pk]))
        self.assertEqual(r2.status_code, 200)
        self.assertContains(r2, "quiz.js?v=20261230-reqans")
        self.assertContains(r2, "← Previous question")
        self.assertContains(r2, f"{reverse('quiz', args=[self.a1.pk])}?view=prev")

        # Editable previous question view MUST NOT leak explanation or right/wrong verdict
        rp = self.client.get(f"{reverse('quiz', args=[self.a1.pk])}?view=prev")
        self.assertEqual(rp.status_code, 200)
        self.assertContains(rp, self.q1.stem)
        self.assertContains(rp, "Save change")
        self.assertContains(rp, "Back to current question →")
        self.assertContains(rp, "Submitted · Editable")
        self.assertNotContains(rp, "SECRET_EXPLANATION_Q1_DO_NOT_LEAK")
        self.assertNotContains(rp, "Correct answer")
        self.assertNotContains(rp, "Incorrect")

        # Default URL without ?view=prev still redirects to diagnostic_session
        rd = self.client.get(reverse("quiz", args=[self.a1.pk]))
        self.assertRedirects(
            rd,
            reverse("diagnostic_session", args=[self.session.pk]),
            fetch_redirect_response=False,
        )

        # POST to default URL WITHOUT ?view=prev stays blocked
        post_blocked = self.client.post(
            reverse("quiz", args=[self.a1.pk]),
            {"answer": "2", "revision": str(self.a1.revision)},
        )
        self.assertRedirects(
            post_blocked,
            reverse("diagnostic_session", args=[self.session.pk]),
            fetch_redirect_response=False,
        )

        # POST to ?view=prev while Running updates answer, withdraws Mistake, preserves original snapshot, logs event, leaks nothing
        post_edit = self.client.post(
            f"{reverse('quiz', args=[self.a1.pk])}?view=prev",
            {
                "answer": "2",  # key=2 => correct!
                "confidence": "Fully confident",
                "revision": str(self.a1.revision),
                "action": "save_and_return",
            },
        )
        self.assertRedirects(post_edit, reverse("quiz", args=[self.a2.pk]), fetch_redirect_response=False)
        self.a1.refresh_from_db()
        self.i1.refresh_from_db()
        self.assertEqual(self.a1.answer, 2)
        self.assertTrue(self.a1.correct)
        self.assertEqual(self.a1.confidence, "Fully confident")
        self.assertEqual(self.i1.changes, 1)
        self.assertEqual(self.i1.original["answer"], 1)  # Original snapshot immutable!
        self.assertEqual(Mistake.objects.get(origin=self.a1).status, "Withdrawn")
        self.assertTrue(
            LearningEvent.objects.filter(
                attempt=self.a1, event__startswith="diagnostic_revised:"
            ).exists()
        )

        # Cross-student isolation
        self.client.force_login(self.other)
        self.assertEqual(
            self.client.get(f"{reverse('quiz', args=[self.a1.pk])}?view=prev").status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"{reverse('quiz', args=[self.a1.pk])}?view=prev",
                {"answer": "0", "revision": str(self.a1.revision)},
            ).status_code,
            404,
        )

    def test_blank_submit_stays_on_question_until_option_or_skip(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("quiz", args=[self.a2.pk]),
            {"revision": str(self.a2.revision)},
        )
        self.assertRedirects(resp, reverse("quiz", args=[self.a2.pk]))
        self.a2.refresh_from_db()
        self.assertIsNone(self.a2.submitted)
        self.assertFalse(DiagnosticItem.objects.filter(session=self.session, position=3).exists())

        # Explicit Skip action DOES proceed without an answer
        skip_r = self.client.post(
            reverse("quiz", args=[self.a2.pk]),
            {"revision": str(self.a2.revision), "action": "skip"},
        )
        self.assertEqual(skip_r.status_code, 302)
        self.a2.refresh_from_db()
        self.assertIsNotNone(self.a2.submitted)
        self.assertIsNone(self.a2.answer)

    def test_finishing_diagnostic_auto_advances_onboarding_to_baseline_report(self):
        from study.models import StudentOnboarding

        ob = StudentOnboarding.objects.create(
            user=self.user, current_step=4, completed_steps=[1, 2, 3]
        )
        self.client.force_login(self.user)
        # Finish final diagnostic question (no Q3 exists) => auto-redirect to Step 5 baseline_report!
        r = self.client.post(
            reverse("quiz", args=[self.a2.pk]),
            {"revision": str(self.a2.revision), "action": "skip"},
        )
        self.assertRedirects(r, reverse("baseline_report"), fetch_redirect_response=False)
        ob.refresh_from_db()
        self.assertIn(4, ob.completed_steps)
        self.assertEqual(ob.current_step, 5)

        # Visiting /onboarding/diagnostic/ does NOT ask to retake diagnostic — auto-redirects to Step 5!
        r_step4 = self.client.get(reverse("onboarding_diagnostic"))
        self.assertRedirects(r_step4, reverse("baseline_report"), fetch_redirect_response=False)

        # Diagnostic report itself shows Continue to Baseline Report button
        r_rep = self.client.get(reverse("diagnostic_session", args=[self.session.pk]))
        self.assertEqual(r_rep.status_code, 200)
        self.assertContains(r_rep, "Continue to Baseline Report (Step 5) →")

        # Diagnostics overview shows baseline done & collapses optional retake
        r_ov = self.client.get(reverse("diagnostics"))
        self.assertEqual(r_ov.status_code, 200)
        self.assertContains(r_ov, "Your baseline diagnostic is done")
        self.assertContains(r_ov, "Start another optional diagnostic")

    def test_stuck_running_diagnostic_has_pause_and_end_buttons_on_overview(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse("diagnostics"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Pause")
        self.assertContains(r, "End &amp; unlock app")

    def test_confidence_adaptive_ranking_and_six_branch_tree(self):
        from study.mock_service import _difficulty_rank_for_confidence
        from study.orchestrator import branch_label_for_concept, build_subject_tree

        # Low confidence => Easy first; High confidence => Hard first (never skips!)
        low = {"status": "rated", "confidence": 20}
        high = {"status": "rated", "confidence": 90}
        self.assertLess(
            _difficulty_rank_for_confidence("Easy", low),
            _difficulty_rank_for_confidence("Hard", low),
        )
        self.assertLess(
            _difficulty_rank_for_confidence("Hard", high),
            _difficulty_rank_for_confidence("Easy", high),
        )

        # 6 canonical NEET branches
        self.assertEqual(branch_label_for_concept("Physics", "p1-1", "Mechanics"), "Physics")
        self.assertEqual(branch_label_for_concept("Chemistry", "c2-1", "Atomic Structure"), "Physical Chemistry")
        self.assertEqual(branch_label_for_concept("Chemistry", "c14-1", "Hydrocarbons"), "Organic Chemistry")
        self.assertEqual(branch_label_for_concept("Chemistry", "c10-1", "Coordination Compounds"), "Inorganic Chemistry")
        self.assertEqual(branch_label_for_concept("Biology", "b2-1", "Plant Kingdom"), "Botany")
        self.assertEqual(branch_label_for_concept("Biology", "b6-3", "Human Physiology"), "Zoology")

        tree = build_subject_tree(
            [{"concept": self.concept, "status": "Not assessed", "count": 0, "right": 0, "mode": ""}]
        )
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0]["label"], "Inorganic Chemistry")
        self.assertEqual(tree[0]["chapters"][0]["name"], "Chemical Bonding")
        self.assertEqual(tree[0]["chapters"][0]["concepts"][0]["concept"], self.concept)

    def test_diagnostic_submit_auto_advances_to_next_question(self):
        q3 = Question.objects.create(
            code="q-quiz-3",
            family="fam-quiz-3",
            concept=self.concept,
            reference=self.src,
            state="Demo",
            authoring="Demo",
            demo=True,
            purpose="Diagnostic",
            difficulty="Easy",
            stem="Bond order of H2?",
            options=["0", "0.5", "1", "2"],
            key=2,
            explanation="H2 has 2 bonding and 0 antibonding electrons.",
            source="demo",
            syllabus="demo-v1",
        )
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("quiz", args=[self.a2.pk]),
            {"answer": "0", "confidence": "Partially confident", "revision": str(self.a2.revision)},
        )
        self.assertEqual(resp.status_code, 302)
        next_item = DiagnosticItem.objects.filter(session=self.session, position=3).first()
        self.assertIsNotNone(next_item)
        self.assertEqual(next_item.attempt.question_id, q3.pk)
        self.assertEqual(resp.url, reverse("quiz", args=[next_item.attempt_id]))
