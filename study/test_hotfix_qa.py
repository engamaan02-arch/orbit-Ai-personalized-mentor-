"""Regression tests for live production QA hotfixes (P0 mock save, P1 renderer/planner/tutor)."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from intelligence.brain import _build_grounded_teaching_answer
from intelligence.brain_intents import classify_intent
from study import planner
from study.mock_service import create_mock_session
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    Mistake,
    Profile,
    Question,
)
from study.templatetags.academic import academic, tutor_md


class LiveProductionQAHotfixTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("qa_fix_u1", password="qa-fix-password-1")
        Profile.objects.create(user=self.user, name="QA Fix", minutes=120)
        AccountSecurity.objects.create(user=self.user, preview_enabled=True)
        self.src = AcademicSource.objects.create(
            code="qafix-src", category="Original", name="QAFix", provider="Orbit",
            reference="qafix", syllabus="nmc-2026-map2",
        )
        self.c_p = Concept.objects.create(
            code="p6-3", subject="Physics", chapter="Gravitation", name="Escape & Orbital Speed", task="T"
        )
        self.q_match = Question.objects.create(
            code="qafix-match", family="qafix-fam-1", concept=self.c_p,
            purpose="Practice", state="Pending", demo=False, difficulty="Medium",
            stem=(
                "Quantum physics — Match A–C with 1–3.\n"
                "A. Photoelectric current\nB. Matter wavelength\nC. Electron volt\n"
                "1. emitted charge collected per time\n2. Planck constant divided by momentum\n3. energy unit"
            ),
            options=["A-1,B-2,C-3", "A-2,B-1,C-3", "A-3,B-2,C-1", "A-1,B-3,C-2"],
            key=0, explanation="Line 1\nLine 2 verified explanation.",
            source="qafix", reference=self.src, syllabus="nmc-2026-map2",
        )
        self.q_std = Question.objects.create(
            code="qafix-std", family="qafix-fam-2", concept=self.c_p,
            purpose="Practice", state="Pending", demo=False, difficulty="Easy",
            stem="Escape speed equals sqrt(2) times orbital speed.",
            options=["True", "False", "Half", "Zero"], key=0,
            explanation="v_e = sqrt(2) v_o", source="qafix", reference=self.src, syllabus="nmc-2026-map2",
        )

    def test_p0_mock_save_both_js_and_form_plus_submit_and_mistakes(self):
        sess = create_mock_session(
            self.user, "Preview", mode_kind="custom", subject_filter="Physics",
            question_count=2, duration_minutes=10,
        )
        c = Client()
        c.force_login(self.user)
        # 1. Ordinary HTML form POST (Save & Next) on Q1
        r_form = c.post(
            f"/mocks/{sess.public_id}/save/",
            {"position": 1, "selected_display": 0, "marked_for_review": "0", "confidence": "Mostly sure", "next_position": 2},
        )
        self.assertEqual(r_form.status_code, 302)
        # 2. JSON autosave POST on Q2
        r_json = c.post(
            f"/mocks/{sess.public_id}/save/",
            data='{"position": 2, "selected_display": 1, "marked_for_review": false, "confidence": "Not sure", "delta_seconds": 10}',
            content_type="application/json",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(r_json.status_code, 200)
        self.assertTrue(r_json.json()["accepted"])
        self.assertFalse(r_json.json()["solution_revealed"])

        # Reload confirms answered count persisted (NOT Answered 0!)
        r_take = c.get(f"/mocks/{sess.public_id}/?q=1")
        self.assertEqual(r_take.status_code, 200)
        self.assertContains(r_take, "Answered (2)")

        # Submit & verify scoring + mistakes created + result page renders clean match table!
        r_sub = c.post(f"/mocks/{sess.public_id}/submit/")
        self.assertEqual(r_sub.status_code, 302)
        sess.refresh_from_db()
        self.assertEqual(Attempt.objects.filter(user=self.user).count(), 2)
        self.assertEqual(Mistake.objects.filter(origin__user=self.user).count(), sess.result_snapshot["wrong"])
        r_res = c.get(f"/mocks/{sess.public_id}/result/")
        self.assertEqual(r_res.status_code, 200)
        self.assertNotIn("&lt;br&gt;", r_res.content.decode("utf-8"))

    def test_p1_compact_match_table_and_no_literal_br(self):
        html = str(academic(self.q_match.stem))
        self.assertIn("orbit-match-table", html)
        self.assertIn("Photoelectric current", html)
        self.assertIn("Planck constant divided by momentum", html)
        self.assertNotIn("&lt;br&gt;", html)

        fallback = str(academic("Line one\nLine two"))
        self.assertIn("<br>", fallback)
        self.assertNotIn("&lt;br&gt;", fallback)

    def test_p1_planner_keeps_coherent_subject_focus_blocks(self):
        pref = planner.PlanningPreferences(user=self.user, session_minutes=45, break_minutes=10, windows="* 08:00-12:00")
        rules = planner.PlanningPolicy(version="qa").rules
        tasks = [
            dict(key="p1", code="p1", subject="Physics", group="Learning", minutes=5, priority=10, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title="P1", explanation="", reasons=[]),
            dict(key="c1", code="c1", subject="Chemistry", group="Learning", minutes=5, priority=10, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title="C1", explanation="", reasons=[]),
            dict(key="p2", code="p2", subject="Physics", group="Learning", minutes=6, priority=9, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title="P2", explanation="", reasons=[]),
            dict(key="p3", code="p3", subject="Physics", group="Learning", minutes=6, priority=9, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title="P3", explanation="", reasons=[]),
            dict(key="c2", code="c2", subject="Chemistry", group="Learning", minutes=6, priority=9, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title="C2", explanation="", reasons=[]),
        ]
        days, _ = planner.schedule(tasks, [(timezone.localdate(), 120, [(480, 720)])], pref, rules)
        seq = [r["subject"] for r in days[0]["rows"] if r.get("kind") != "Break"]
        # Coherent subject blocks: Chemistry stays grouped together, then Physics stays grouped together!
        self.assertEqual(seq, ["Chemistry", "Chemistry", "Physics", "Physics", "Physics"])

    def test_p1_planner_prevents_subject_starvation_on_218m_day(self):
        pref = planner.PlanningPreferences(
            user=self.user, session_minutes=45, break_minutes=10, windows="* 08:00-14:00"
        )
        rules = planner.PlanningPolicy(version="qa").rules
        # Strongly asymmetric queue: 25 Physics (150m) + 10 Chemistry (60m) + 10 Biology (60m)
        tasks = []
        for i in range(25):
            tasks.append(dict(key=f"p{i}", code=f"p{i}", subject="Physics", group="Learning", minutes=6, priority=30 - (i // 5), due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title=f"P{i}", explanation="", reasons=[]))
        for i in range(10):
            tasks.append(dict(key=f"c{i}", code=f"c{i}", subject="Chemistry", group="Learning", minutes=6, priority=20, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title=f"C{i}", explanation="", reasons=[]))
        for i in range(10):
            tasks.append(dict(key=f"b{i}", code=f"b{i}", subject="Biology", group="Learning", minutes=6, priority=18, due=None, requires=None, blocks=[], deps=[], kind="Lesson", item=None, title=f"B{i}", explanation="", reasons=[]))
        days, _ = planner.schedule(tasks, [(timezone.localdate(), 218, [(480, 840)])], pref, rules)
        subjs = days[0]["subjects"]
        # ZERO subject starvation: ALL three subjects MUST receive meaningful study blocks!
        self.assertGreaterEqual(subjs.get("Physics", 0), 42)
        self.assertGreaterEqual(subjs.get("Chemistry", 0), 42)
        self.assertGreaterEqual(subjs.get("Biology", 0), 42)
        # Also verify blocks stay coherent (not ping-ponging every 6 minutes!)
        seq = [r["subject"] for r in days[0]["rows"] if r.get("kind") != "Break"]
        switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
        self.assertLessEqual(switches, 8)

    def test_p1_tutor_md_xss_safe_and_escape_velocity_derivation(self):
        rendered = str(tutor_md("**Bold** `v_e` <script>alert(1)</script>\nLine 2"))
        self.assertIn("<strong>Bold</strong>", rendered)
        self.assertIn("<code>v_e</code>", rendered)
        self.assertIn("<br>", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

        q = "Explain escape velocity vs orbital velocity with derivation and worked numerical example"
        ans, _, _ = _build_grounded_teaching_answer(
            self.user, "Preview", "p6-3", q, "English", classify_intent(q, concept_code="p6-3"), []
        )
        self.assertIn("Step-by-step derivation", ans)
        self.assertIn("7.92", ans)
        self.assertIn("11.2", ans)
