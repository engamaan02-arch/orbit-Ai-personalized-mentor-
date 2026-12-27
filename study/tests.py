import sqlite3
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils.timezone import localdate

from .engine import queue
from .models import Attempt, Concept, Mistake, Profile, Question


@override_settings(REVIEW_DAYS=3)
class Loop(TestCase):
    def test_scope_family_and_owner(self):
        issue = self.answer(False).mistake
        q = Question.objects.filter(concept_id="ohm", purpose="Retest").first()
        other = User.objects.create_user("other")
        Profile.objects.create(user=other, name="Other")
        self.client.force_login(other)
        data = {"item": q.pk, "completed": "yes", "issue": issue.pk}
        self.client.post("/start/ohm/", data)
        self.assertFalse(other.attempt_set.exists())
        self.client.force_login(self.user)
        self.client.post("/start/cell/", data)
        Question.objects.filter(pk=q.pk).update(state="Draft")
        self.client.post("/start/ohm/", data)
        Question.objects.filter(pk=q.pk).update(
            state="Demo", family=issue.origin.family
        )
        self.client.post("/start/ohm/", data)
        self.assertEqual(Attempt.objects.count(), 1)

    def test_delayed_recurrence(self):
        issue = self.answer(False).mistake
        a = self.answer(True)
        with patch("study.engine.localdate", return_value=a.due):
            passed = self.answer(True)
        with patch("study.engine.localdate", return_value=passed.due):
            self.answer(False)
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Reopened")
        self.assertEqual(issue.checks.count(), 3)
        self.assertEqual(self.client.get("/").context["opened"], 1)
        self.assertEqual(issue.recurrences.count(), 1)

    def test_daily_override(self):
        self.client.post("/time/", {"minutes": 0})
        self.client.logout()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/").context["minutes"], 0)
        with patch(
            "study.views.localdate", return_value=localdate() + timedelta(days=1)
        ):
            self.assertEqual(self.client.get("/").context["minutes"], 30)
        self.client.post("/time/", {"minutes": 10})
        self.assertEqual(self.client.get("/").context["capacity"], 8)
        self.client.post("/time/", {"undo": "1"})
        self.assertEqual(self.client.get("/").context["minutes"], 30)

    def test_query_growth(self):
        def measure():
            with CaptureQueriesContext(connection) as queries:
                self.assertContains(self.client.get("/"), "No independent checks yet")
            return len(queries)

        small = measure()
        Concept.objects.bulk_create(
            [Concept(code=str(n), name="Empty") for n in range(27)]
        )
        self.assertLessEqual(measure(), small + 1)

    def test_guided(self):
        issue = self.answer(False).mistake
        row = next(r for r in queue(self.user) if r["issue"] == issue)
        q = row["guided"]
        url = self.client.post("/start/ohm/", {"item": q.pk, "issue": issue.pk}).url
        a = Attempt.objects.get(question=q)
        self.client.post(url, {"revision": 0, "answer": a.option_order.index(q.key)})
        a.refresh_from_db()
        self.assertTrue(a.correct)
        self.assertFalse(a.independent)
        row = next(r for r in queue(self.user) if r["issue"] == issue)
        self.assertEqual(row["count"], 1)
        self.assertEqual(row["mode"], "Retest")
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Correction assigned")

    def test_second_diagnostic(self):
        first = self.answer(True, "Guess")
        second = self.answer(True)
        self.assertNotEqual(first.family, second.family)
        self.assertEqual(second.question.purpose, "Diagnostic")
        self.assertEqual(self.client.get("/").context["opened"], 0)

    def test_permutation(self):
        with patch(
            "study.views.SystemRandom.shuffle",
            side_effect=lambda order: order.reverse(),
        ) as shuffle:
            url, q = self.begin()
            self.assertEqual(shuffle.call_count, 1)
        html = self.client.get(url).content.decode()
        self.assertLess(
            html.index(">" + q.options[3] + "<"), html.index(">" + q.options[0] + "<")
        )
        self.assertNotIn("option_order", html)
        for revision, index in enumerate([0, None, 1]):
            data = {"action": "save", "revision": revision}
            if index is not None:
                data["answer"] = index
            self.client.post(url, data)
            self.assertEqual(
                Attempt.objects.get().answer, None if index is None else 3 - index
            )
        self.assertContains(self.client.get(url), 'value="1" checked')
        result = self.client.post(
            url, {"revision": 3, "answer": 3 - q.key}, follow=True
        )
        self.assertContains(result, "Correct answer")
        self.assertTrue(Attempt.objects.get().correct)
        record = self.client.get("/export/").json()["attempts"][0]
        self.assertEqual(record["option_order"], [3, 2, 1, 0])
        self.assertEqual(record["answer"], q.key)

    def test_positional(self):
        Question.objects.update(shuffle_safe=False)
        with patch("study.views.SystemRandom.shuffle") as shuffle:
            self.begin()
            shuffle.assert_not_called()
        self.assertEqual(Attempt.objects.get().option_order, [0, 1, 2, 3])

    def mock_post(self, **extra):
        data = dict(title="Synthetic", date=localdate(), maximum=100, score=90)
        return self.client.post("/mock/", data | extra)

    def test_future_mock(self):
        self.assertContains(
            self.mock_post(date=localdate() + timedelta(days=1)), "future"
        )
        self.assertFalse(self.user.mock_set.exists())

    def test_mock_total(self):
        self.assertContains(
            self.mock_post(physics=10, chemistry=10, biology=10), "add up"
        )
        self.assertContains(self.mock_post(maximum=0), "positive")
        self.assertEqual(self.mock_post(physics=-5, score=-5).status_code, 302)
        self.assertEqual(
            self.mock_post(physics=-5, chemistry=0, biology=0, score=-5).status_code,
            302,
        )

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.user = User.objects.create_user("pilot", password="test-only")

    def setUp(self):
        self.client.force_login(self.user)
        self.assertRedirects(
            self.client.post(
                "/settings/", {"name": "Test", "minutes": 30, "language": "Hindi"}
            ),
            "/",
        )

    def begin(self, target=None):
        row = next(
            r
            for r in queue(self.user)
            if r["concept"].pk == "ohm" and (target is None or target == r["issue"])
        )
        q = row["question"]
        url = self.client.post(
            "/start/ohm/",
            {
                "item": q.pk,
                "completed": "yes",
                "issue": row["issue"].pk if row["issue"] else "",
            },
        ).url
        self.assertNotContains(self.client.get(url), q.explanation)
        return url, q

    def answer(self, correct, confidence="Fully confident", target=None):
        url, q = self.begin(target)
        data = {
            "answer": Attempt.objects.get(question=q).option_order.index(
                q.key if correct else (q.key + 1) % 4
            ),
            "confidence": confidence,
            "revision": 0,
        }
        self.assertContains(self.client.post(url, data, follow=True), q.explanation)
        self.client.post(url, data)
        return Attempt.objects.get(question=q)

    def test_failed_retest_returns_to_correction(self):
        original = self.answer(False)
        self.answer(False)
        self.assertEqual(original.mistake.status, "Correction assigned")
        self.assertFalse(Mistake.objects.filter(status="Independent retest").exists())

    def test_saved_progress_after_new_session(self):
        url, q = self.begin()
        self.client.post(
            url, {"action": "save", "answer": 0, "confidence": "Guess", "revision": 0}
        )
        self.client.logout()
        self.client.login(username="pilot", password="test-only")
        self.assertContains(self.client.get(url), 'value="0" checked')
        self.assertContains(self.client.get(url), "selected>Guess")
        self.client.post(url, {"answer": 0, "confidence": "Guess", "revision": 1})
        self.client.logout()
        self.client.login(username="pilot", password="test-only")
        self.assertContains(self.client.get(url), q.explanation)
        self.assertContains(self.client.get("/progress/"), "Guess")
        self.assertEqual(Attempt.objects.count(), 1)

    def test_distinct_causes(self):
        first = self.answer(False).mistake
        self.client.post(f"/mistake/{first.pk}/", {"cause": "Question misreading"})
        failed = self.answer(False)
        second = failed.mistake
        self.assertEqual(second.recurrence_of, first)
        self.client.post(f"/mistake/{second.pk}/", {"cause": "Unit conversion error"})
        second.refresh_from_db()
        self.assertIsNone(second.recurrence_of)
        passed = self.answer(True, target=second)
        self.assertEqual(passed.target, second)
        self.assertEqual(self.client.get("/").context["opened"], 1)
        with patch("study.engine.localdate", return_value=passed.due):
            self.answer(True, target=second)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.status, "Correction assigned")
        self.assertEqual(second.status, "Resolved")
        self.assertEqual(first.checks.get(), failed)
        self.assertEqual(second.checks.count(), 2)
        self.assertTrue(
            any(r["issue"] == first and r["mode"] == "Retest" for r in queue(self.user))
        )
        self.assertEqual(
            [x["target_id"] for x in self.client.get("/export/").json()["attempts"]],
            [None, first.pk, second.pk, second.pk],
        )

    def test_invalid_targets_and_skipped_retest(self):
        issue = self.answer(False).mistake
        q = Question.objects.filter(concept_id="ohm", purpose="Retest").first()
        for target, item in [
            ("", q.pk),
            (999, q.pk),
            (issue.pk, Question.objects.filter(purpose="Retention").first().pk),
        ]:
            self.client.post(
                "/start/ohm/", {"item": item, "issue": target, "completed": "yes"}
            )
        self.assertEqual(Attempt.objects.count(), 1)
        url, _ = self.begin()
        self.client.post(url, {"revision": 0})
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Correction assigned")
        self.assertIsNone(issue.checks.get().correct)
        self.answer(False)
        self.assertEqual(self.client.get("/").context["opened"], 1)
        self.assertEqual(issue.checks.count(), 2)

    def test_login_logout(self):
        self.client.post("/logout/")
        for path in ("/", "/progress/", "/quiz/1/", "/export/", "/review/"):
            self.assertEqual(self.client.get(path).status_code, 302)
        self.assertContains(self.client.get("/login/"), "Sign in")
        self.assertRedirects(
            self.client.post("/login/", {"username": "pilot", "password": "test-only"}),
            "/",
        )

    def test_owner(self):
        a = self.answer(False)
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get(f"/quiz/{a.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/mistake/{a.mistake.pk}/").status_code, 404)
        self.assertEqual(self.client.get("/export/").json()["attempts"], [])

    def test_resume(self):
        url, q = self.begin()
        data = {"revision": 0, "answer": 0, "action": "save"}
        self.assertEqual(self.client.post(url, data).json()["revision"], 1)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertContains(self.client.get(url), 'value="0" checked')
        self.assertContains(self.client.get("/"), "Resume")
        self.client.post(url, {"revision": 1, "action": "save"})
        self.assertIsNone(Attempt.objects.get().answer)
        self.client.post(url, {"revision": 2})
        self.assertIsNone(Attempt.objects.get().correct)
        self.assertFalse(Mistake.objects.exists())

    def test_correction(self):
        a = self.answer(False)
        issue = Mistake.objects.get()
        self.client.post(
            f"/mistake/{issue.pk}/",
            {"cause": "Calculation error", "note": "Check units"},
        )
        self.assertContains(self.client.get("/review/"), "Check units")
        b = self.answer(True)
        self.assertNotEqual(a.family, b.family)
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Provisionally resolved")
        self.assertEqual(b.due, localdate() + timedelta(days=3))
        self.assertContains(self.client.get("/progress/"), "Improving")
        b.due = localdate()
        b.save()
        self.assertContains(self.client.get("/"), "Start retention")
        self.answer(True)
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Resolved")
        self.assertEqual(len(self.client.get("/export/").json()["attempts"]), 3)

    def test_reopen(self):
        self.answer(False)
        self.answer(True)
        Attempt.objects.filter(correct=True).update(due=localdate())
        self.answer(False)
        self.assertTrue(Mistake.objects.filter(status="Reopened").exists())

    def test_guess_and_gap(self):
        self.answer(False)
        self.assertTrue(self.answer(True, "Guess").correct)
        self.assertFalse(Attempt.objects.get(correct=True).independent)
        self.answer(False)
        self.assertContains(self.client.get("/practice/"), "Fresh questions required")

    def test_capacity(self):
        self.client.post("/time/", {"minutes": 2})
        self.assertIsNone(self.client.get("/").context["task"])
        self.client.post("/time/", {"undo": 1})
        self.assertIsNotNone(self.client.get("/").context["task"])

    def test_mock(self):
        self.client.post(
            "/mock/",
            {"title": "Paper", "score": 20, "maximum": 40, "date": localdate()},
        )
        self.assertContains(self.client.get("/"), "20/40")
        self.assertContains(self.client.get("/"), "Not assessed", count=3)

    def test_bank(self):
        call_command("seed_demo")
        self.assertEqual(Question.objects.count(), 24)
        q = Question.objects.first()
        q.options = ["A"] * 4
        with self.assertRaises(ValidationError):
            q.save()
        _, q = self.begin()
        with self.assertRaises(ValidationError):
            q.save()

    def test_erase(self):
        self.answer(False)
        self.client.post("/erase/", {"confirm": "DELETE"})
        self.assertTrue(Attempt.objects.exists())
        self.client.post("/erase/", {"confirm": "DELETE", "password": "test-only"})
        self.assertFalse(Attempt.objects.exists())
        self.assertFalse(Mistake.objects.exists())
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_first_login(self):
        self.client.force_login(User.objects.create_user("new"))
        self.assertContains(self.client.get("/", follow=True), "Set up your study day")
        self.assertContains(
            self.client.post(
                "/settings/",
                {"name": "New", "minutes": 3, "language": "English"},
                follow=True,
            ),
            "Start diagnostic",
        )
        self.client.post(
            "/start/ohm/",
            {
                "item": Question.objects.filter(concept_id="ohm", purpose="Diagnostic")
                .first()
                .pk
            },
        )
        self.client.post(
            f"/quiz/{Attempt.objects.get().pk}/", {"revision": 0, "answer": 0}
        )
        self.assertIsNone(self.client.get("/").context["task"])


class Backup(TransactionTestCase):
    def test_populated_restore(self):
        call_command("seed_demo")
        student = User.objects.create_user("restore-test")
        self.client.force_login(student)
        self.client.post(
            "/settings/", {"name": "Restore", "minutes": 30, "language": "English"}
        )
        q = Question.objects.filter(concept_id="ohm", purpose="Diagnostic").first()
        url = self.client.post("/start/ohm/", {"item": q.pk}).url
        self.client.post(
            url,
            {
                "answer": Attempt.objects.get(question=q).option_order.index(
                    (q.key + 1) % 4
                ),
                "revision": 0,
            },
        )
        if connection.vendor == "postgresql":
            from django.core import serializers

            from .models import Mistake

            data = serializers.serialize("json", Mistake.objects.all())
            Mistake.objects.all().delete()
            for record in serializers.deserialize("json", data):
                record.save()
            connection.check_constraints()
            issue = Mistake.objects.select_related("origin").get()
            self.assertEqual(
                (issue.origin.family, issue.origin.correct, issue.status),
                (q.family, False, "Correction assigned"),
            )
            return
        with (
            sqlite3.connect(":memory:") as backup,
            sqlite3.connect(":memory:") as restored,
        ):
            connection.connection.backup(backup)
            backup.backup(restored)
            self.assertEqual(
                restored.execute("pragma integrity_check").fetchone(), ("ok",)
            )
            self.assertEqual(
                restored.execute(
                    "SELECT a.family,a.correct,m.status FROM study_attempt a JOIN study_mistake m ON m.origin_id=a.id"
                ).fetchall(),
                [(q.family, 0, "Correction assigned")],
            )
