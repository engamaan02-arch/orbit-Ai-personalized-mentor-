import json
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils.timezone import localdate

from .content import decide, inventory
from .engine import queue
from .imports import commit, parse, preview
from .models import (
    AcademicSource,
    Attempt,
    Concept,
    Correction,
    GradeChange,
    ImportBatch,
    Mistake,
    Profile,
    Question,
)
from .regrade import correct
from .regrade import preview as impact

BANK = "/admin/study/question/"


def sample(**kw):
    base = dict(
        code="test-item",
        family="fixture-family",
        concept="motion",
        reference="fixture",
        source="Synthetic fixture",
        purpose="Diagnostic",
        difficulty="Easy",
        language="English",
        stem="Test only. Which expression is 2 + 2?",
        a="1",
        b="3",
        c="4",
        d="8",
        answer="B",
        explanation="Synthetic prior rationale",
        shuffle_safe=True,
    )
    return base | kw


def payload(*rows):
    return json.dumps(rows).encode()


class Content(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser("reviewer")
        cls.student = User.objects.create_user("learner")
        Profile.objects.create(user=cls.student, name="Fixture")
        Concept.objects.create(
            code="motion",
            name="Test concept",
            subject="Physics",
            chapter="Fixtures",
            version="fixture",
            task="Check setup",
        )
        Concept.objects.create(code="ohm", name="Demo")
        cls.source = AcademicSource.objects.create(
            code="fixture",
            name="Synthetic",
            provider="Fixture",
            category="Original",
            reference="Local test",
            syllabus="fixture",
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=localdate(),
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def new(self, **fields):
        batch = commit("file.json", payload(sample(**fields)), "tester")
        return batch.question_set.get()

    def approved(self, **fields):
        return decide(
            self.new(**fields).pk,
            self.admin,
            "Approved",
            "Synthetic independent review",
        )

    def deliver(self, q, identity=2, mode="Reviewed", issue=None):
        self.client.force_login(self.student)
        self.client.post("/workspace/", {"workspace": mode})
        with patch(
            "study.views.SystemRandom.shuffle",
            side_effect=lambda order: order.reverse(),
        ):
            path = self.client.post(
                "/start/motion/",
                {"item": q.pk, "completed": "yes", "issue": issue.pk if issue else ""},
            ).url
        a = Attempt.objects.get(question=q, user=self.student)
        html = self.client.get(path)
        self.assertNotContains(html, q.explanation)
        self.assertNotContains(html, "option_order")
        self.client.post(
            path, {"revision": 0, "answer": a.option_order.index(identity)}
        )
        a.refresh_from_db()
        return a

    def test_acceptance(self):
        file = SimpleUploadedFile("test.json", payload(sample()))
        response = self.client.post(BANK + "import/", {"file": file})
        self.assertContains(response, "Confirm import")
        self.assertFalse(Question.objects.exists())
        token = response.context["token"]
        self.assertEqual(
            self.client.post(
                BANK + "import/", {"token": token, "report": 1}
            ).status_code,
            200,
        )
        for _ in range(2):
            self.client.post(BANK + "import/", {"token": token, "confirm": "yes"})
        q = Question.objects.get()
        self.assertEqual(q.state, "Pending")
        path = f"{BANK}{q.pk}/review/"
        self.assertContains(self.client.get(path), "Student preview")
        self.client.post(path, {"action": "Approved", "evidence": "Synthetic check"})
        q.refresh_from_db()
        self.assertEqual(q.state, "Approved")
        a = self.deliver(q)
        self.assertFalse(a.correct)
        self.assertEqual(a.option_order, [3, 2, 1, 0])
        self.assertTrue(Mistake.objects.filter(origin=a).exists())
        self.client.force_login(self.admin)
        path = f"{BANK}{q.pk}/correct/"
        data = {
            "key": "2",
            "reason": "Fixture error",
            "explanation": "Adding gives four.",
        }
        response = self.client.post(path, data)
        self.assertContains(response, "1 affected attempts")
        self.assertFalse(Correction.objects.exists())
        for _ in range(2):
            response = self.client.post(
                path,
                data
                | {
                    "token": response.context["token"] if response.context else token,
                    "confirm": "yes",
                },
            )
            self.assertEqual(response.status_code, 302)
            response = self.client.post(path, data)
        self.assertEqual(GradeChange.objects.count(), 1)
        a.refresh_from_db()
        self.assertEqual((a.answer, a.question.key, a.effective.key), (2, 1, 2))
        self.assertEqual(a.effective.version, 2)
        self.assertTrue(a.correct and a.independent and a.due)
        self.assertEqual(a.mistake.status, "Withdrawn")
        self.assertEqual(GradeChange.objects.get().before["correct"], False)
        self.assertEqual(queue(self.student, "Reviewed")[0]["right"], 1)
        response = self.client.get(BANK + "coverage/")
        self.assertEqual(response.context["metrics"]["Approved"], 1)
        self.assertEqual(response.context["metrics"]["Archived"], 1)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(f"/quiz/{a.pk}/"), "Adding gives four.")
        self.assertEqual(self.client.get("/").context["opened"], 0)

    def test_csv_demo_and_template(self):
        for ext in ("csv", "json"):
            raw = Path("examples/demo." + ext).read_bytes()
            self.assertEqual(len(preview("f." + ext, raw)[0]), 1)
            self.assertEqual(
                self.client.get(BANK + "examples/template." + ext + "/").status_code,
                200,
            )
        self.assertFalse(ImportBatch.objects.exists())
        b = commit("f.csv", Path("examples/demo.csv").read_bytes(), "tester")
        q = b.question_set.get()
        with self.assertRaises(ValidationError):
            decide(q.pk, self.admin, "Approved", "never")
        decide(q.pk, self.admin, "Demo", "Demo only")
        self.assertFalse(inventory("Reviewed").exists())

    def test_malformed(self):
        for name, raw in [
            ("a.csv", b"a,a\nx,y"),
            ("x.json", b"{"),
            ("x.json", b'[{"x":1,"x":2}]'),
            ("x.exe", b"x"),
            ("a.csv", b"x" * 1000001),
        ]:
            with self.assertRaises(ValueError):
                parse(name, raw)
        for changes in [
            dict(code=""),
            dict(reference="no"),
            dict(concept="missing"),
            dict(a=""),
            dict(d="  1 "),
            dict(answer=0),
            dict(answer="AB"),
            dict(explanation=" "),
            dict(state="Approved"),
            dict(language="xx"),
            dict(purpose="exam"),
            dict(seconds=-1),
            dict(difficulty="none"),
            dict(stem=r"\(x^{2\)"),
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                commit("file.json", payload(sample(**changes)), "invalid")
        self.assertFalse(Question.objects.exists())

    def test_duplicate_and_rollback(self):
        with self.assertRaises(ValidationError):
            commit(
                "f.json",
                payload(
                    sample(),
                    sample(
                        code="other",
                        stem=" test ONLY.  Which expression is 2 + 2? ",
                        b="4",
                        c="3",
                    ),
                ),
                "tester",
            )
        with (
            patch.object(Question.objects, "bulk_create", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            self.new()
        self.assertFalse(ImportBatch.objects.exists())
        self.approved()
        with self.assertRaises(ValidationError):
            self.new(stem="Other")
        q = self.new(
            code="other", family="other", stem="Test only. Which expression is 3 + 5?"
        )
        self.assertContains(self.client.get(BANK + "coverage/"), "other")
        with self.assertRaises(ValidationError):
            decide(q.pk, self.admin, "Approved", "review")
        decide(
            q.pk,
            self.admin,
            "Classify",
            "Reviewed different operation",
            "Related question",
        )
        self.assertTrue(q.events.exists())

    def test_permissions_and_sources(self):
        q = self.new()
        self.client.force_login(self.student)
        for path in ("coverage/", "import/", f"{q.pk}/review/", f"{q.pk}/correct/"):
            self.assertNotEqual(self.client.get(BANK + path).status_code, 200)
        self.source.can_redistribute = False
        self.source.save()
        with self.assertRaises(ValidationError):
            decide(q.pk, self.admin, "Approved", "evidence")
        self.assertFalse(inventory("Reviewed").exists())

    def test_isolation_and_reservations(self):
        q = self.approved(purpose="Mock", reserved=True)
        self.assertFalse(inventory("Demo").exists())
        self.assertFalse(inventory("Reviewed").exists())
        self.assertTrue(inventory("Independent").exists())
        a = self.deliver(q, 1, "Independent")
        self.assertTrue(a.correct)
        self.assertFalse(inventory("Independent", self.student).exists())
        self.client.post("/workspace/", {"workspace": "Demo"})
        self.assertNotContains(self.client.get("/progress/"), q.stem)
        self.assertEqual(self.client.get("/").context["completed"], 0)
        self.client.post("/workspace/", {"workspace": "Reviewed"})
        self.assertContains(self.client.get("/"), "No fresh approved")

    def test_family(self):
        q = self.approved()
        self.approved(code="variant", stem="Different prompt")
        self.deliver(q)
        self.assertFalse(inventory("Reviewed", self.student).exists())

    def test_exclusions_and_versions(self):
        q = self.approved()
        decide(q.pk, self.admin, "Disputed", "Hold")
        self.assertFalse(inventory("Reviewed").exists())
        revised = decide(q.pk, self.admin, "Revise", "Fix wording")
        self.assertEqual(revised.code, q.code)
        decide(revised.pk, self.admin, "Rejected", "Reject wording")
        self.assertFalse(inventory("Reviewed").exists())
        with self.assertRaises(ValidationError):
            q.save()

    def test_wrong_after_regrade_and_void(self):
        q = self.approved()
        a = self.deliver(q, 1)
        with self.assertRaises(ValidationError):
            correct(q.pk, self.admin, 2, "Bad key", "Four", "stale", True)
        op = correct(q.pk, self.admin, 2, "Bad key", "Four", impact(q, 2)[1], True)
        a.refresh_from_db()
        self.assertFalse(a.correct)
        self.assertIsNone(a.due)
        self.assertEqual(a.mistake.status, "Correction assigned")
        v = op.replacement
        correct(v.pk, self.admin, None, "No reliable key", "", impact(v, None)[1], True)
        a.refresh_from_db()
        self.assertTrue(a.invalid)
        self.assertFalse(a.independent)
        self.assertIsNone(a.correct)
        self.assertEqual(a.mistake.status, "Withdrawn")
        self.assertEqual(a.changes.count(), 2)
        self.assertEqual(queue(self.student, "Reviewed"), [])

    def test_retest_reopens(self):
        root = self.deliver(self.approved()).mistake
        q = self.approved(
            code="retry", family="retest", stem="Fresh setup", purpose="Retest"
        )
        self.deliver(q, 1, issue=root)
        self.assertEqual(
            Mistake.objects.get(pk=root.pk).status, "Provisionally resolved"
        )
        correct(q.pk, self.admin, 2, "Fixture", "Four", impact(q, 2)[1], True)
        root.refresh_from_db()
        self.assertEqual(root.status, "Correction assigned")
        self.assertEqual(root.recurrences.count(), 1)

    def test_query_and_escape(self):
        q = self.approved(stem=r"\(\frac{1}{2}\) <script>alert(1)</script>")
        self.assertContains(self.client.get(f"{BANK}{q.pk}/review/"), "&lt;script&gt;")
        self.assertContains(self.client.get(BANK), "Coverage")
        with CaptureQueriesContext(connection) as queries:
            queue(self.student, "Reviewed")
        self.assertLessEqual(len(queries), 5)

    def test_manual_creation_and_export(self):
        data = sample()
        data.update(
            key=0,
            options=json.dumps(["1", "2", "3", "4"]),
            seconds=60,
            syllabus="fixture",
            authoring="Human",
            notation="Plain",
            skill="Recall",
            kind="Single MCQ",
        )
        res = self.client.post(BANK + "add/", data)
        self.assertEqual(res.status_code, 302)
        q = Question.objects.get()
        self.assertEqual(q.state, "Draft")
        self.assertTrue(q.events.exists())
        result = self.client.post(
            BANK, {"_selected_action": [q.pk], "action": "export_selected", "index": 0}
        )
        self.assertEqual(result.json()[0]["code"], q.code)
        self.assertContains(self.client.get(BANK + f"{q.pk}/change/"), "Review")

    def test_rollback_and_unrelated_data(self):
        q = self.approved()
        a = self.deliver(q, 2)
        old = a.mistake
        old.note = "Preserved"
        old.save()
        other = User.objects.create_user("unaffected")
        unrelated = Attempt.objects.create(
            question=self.approved(code="unrelated", family="other", stem="Unrelated"),
            family="other",
            user=other,
            answer=0,
            workspace="Reviewed",
        )
        before = Attempt.objects.filter(pk=unrelated.pk).values().get()
        token = impact(q, 2)[1]
        with (
            patch.object(GradeChange.objects, "create", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            correct(q.pk, self.admin, 2, "Fixture", "Four", token, True)
        a.refresh_from_db()
        self.assertFalse(a.correct)
        self.assertFalse(Correction.objects.exists())
        self.assertEqual(Question.objects.filter(code=q.code).count(), 1)
        correct(q.pk, self.admin, 2, "Fixture", "Four", token, True)
        old.refresh_from_db()
        self.assertEqual(old.note, "Preserved")
        self.assertEqual(old.status, "Withdrawn")
        self.assertEqual(before, Attempt.objects.filter(pk=unrelated.pk).values().get())

    def test_source_revocation(self):
        self.approved()
        self.assertTrue(inventory("Reviewed").exists())
        self.source.verified = False
        self.source.save()
        self.assertFalse(inventory("Reviewed").exists())

    def test_coverage_and_exposure(self):
        first = self.approved()
        for purpose in ["Guided", "Retest", "Retention"]:
            self.approved(code=purpose, stem=purpose, family=purpose, purpose=purpose)
        coverage = BANK + "coverage/"
        self.assertFalse(
            self.client.get(coverage, {"concept_id": "motion"}).context["gaps"]
        )
        self.deliver(first)
        self.client.force_login(self.admin)
        response = self.client.get(
            coverage, {"concept_id": "motion", "learner": self.student.pk}
        )
        self.assertEqual(response.context["gaps"][0][1], "Diagnostic")
        self.assertEqual(response.context["metrics"]["Practice families"], 3)

    def test_invalid_form_and_integrity(self):
        q = self.new()
        with self.assertRaises(ValidationError):
            decide(q.pk, self.admin, "Approved", " ")
        with self.assertRaises(ValidationError):
            self.new(code="new", stem="Another", diagram="../../x")
        with self.assertRaises(ValidationError):
            self.new(code="new", stem="Another", purpose="Mock")
        with self.assertRaises(ValidationError):
            self.new(code="new", stem="Another", secondary="motion")
        self.client.post(BANK + "import/", {"token": "bad", "confirm": "yes"})
        self.assertEqual(Question.objects.count(), 1)

    def test_demo_stays_separate_after_correction(self):
        from django.core.management import call_command

        call_command("seed_demo")
        q = Question.objects.filter(concept_id="ohm", purpose="Diagnostic").first()
        self.client.force_login(self.student)
        url = self.client.post("/start/ohm/", {"item": q.pk}).url
        a = Attempt.objects.get(question=q)
        index = (q.key + 1) % 4
        self.client.post(url, {"revision": 0, "answer": a.option_order.index(index)})
        self.assertEqual(impact(q, index)[0][0]["new"], True)
        op = correct(
            q.pk,
            self.admin,
            index,
            "Test-only correction",
            "Demo only",
            impact(q, index)[1],
            True,
        )
        self.assertTrue(op.replacement.demo)
        self.assertEqual(op.replacement.state, "Demo")
        self.assertFalse(inventory("Reviewed").exists())
        self.assertFalse(queue(self.student, "Reviewed"))
        self.assertEqual(self.client.get("/").context["opened"], 0)

    def test_unchanged_miss_keeps_retest_evidence(self):
        original = self.approved()
        issue = self.deliver(original, 0).mistake
        retest = self.approved(
            code="next", family="next", purpose="Retest", stem="Different check"
        )
        self.deliver(retest, 1, issue=issue)
        correct(
            original.pk,
            self.admin,
            2,
            "Correction",
            "Four",
            impact(original, 2)[1],
            True,
        )
        issue.refresh_from_db()
        self.assertEqual(issue.status, "Provisionally resolved")
        self.assertEqual(issue.checks.count(), 1)

    def test_report_and_cli_dry_run(self):
        from io import StringIO

        from django.core.management import call_command

        call_command(
            "import_questions", "examples/demo.json", "--dry-run", stdout=StringIO()
        )
        self.assertEqual(Question.objects.count(), 0)
        data = payload(sample(), sample(code="x", stem="Correct answer: B"))
        result = self.client.post(
            BANK + "import/", {"file": SimpleUploadedFile("bad.json", data)}
        )
        self.assertNotContains(result, "Confirm import")
        token = result.context["token"]
        report = self.client.post(
            BANK + "import/", {"token": token, "report": "yes"}
        ).json()
        self.assertTrue(any(r["level"] == "Error" and r["row"] == 2 for r in report))
        self.client.post(BANK + "import/", {"token": token, "confirm": "yes"})
        self.assertFalse(ImportBatch.objects.exists())

    def test_query_growth(self):
        def measure():
            with CaptureQueriesContext(connection) as captured:
                response = self.client.get(BANK + "coverage/")
                self.assertEqual(response.status_code, 200)
                queue(self.student, "Reviewed")
            return len(captured)

        self.new()
        baseline = measure()
        commit(
            "more.json",
            payload(
                *(sample(code=f"batch{i}", stem=f"Test number {i}") for i in range(100))
            ),
            "tester",
        )
        self.assertLessEqual(measure(), baseline + 1)

    def test_pending_restricted_roles(self):
        from django.contrib.auth.models import Permission

        author = User.objects.create_user("author", is_staff=True)
        author.user_permissions.add(Permission.objects.get(codename="add_question"))
        q = self.new()
        self.client.force_login(author)
        response = self.client.post(
            f"{BANK}{q.pk}/review/",
            {"action": "Approved", "evidence": "No review permission"},
        )
        self.assertEqual(response.status_code, 403)
        q.refresh_from_db()
        self.assertEqual(q.state, "Pending")
        self.assertFalse(inventory("Reviewed").exists())

    def test_open_attempt_blocks_correction(self):
        q = self.approved()
        a = Attempt.objects.create(
            question=q, user=self.student, workspace="Reviewed", family=q.family
        )
        token = impact(q, 2)[1]
        with self.assertRaises(ValidationError):
            correct(q.pk, self.admin, 2, "Reason", "Four", token, True)
        self.assertFalse(Correction.objects.exists())
        self.assertIsNone(Attempt.objects.get(pk=a.pk).submitted)

    def test_unconfirmed_and_tampered_correction(self):
        q = self.approved()
        a = self.deliver(q)
        token = impact(q, 2)[1]
        with self.assertRaises(ValidationError):
            correct(q.pk, self.admin, 2, "Reason", "Four", token)
        self.client.force_login(self.admin)
        path = f"{BANK}{q.pk}/correct/"
        data = {"key": "2", "reason": "Correction", "explanation": "Four"}
        preview_token = self.client.post(path, data).context["token"]
        self.client.post(
            path, data | {"key": "3", "token": preview_token, "confirm": "yes"}
        )
        a.refresh_from_db()
        self.assertFalse(a.correct)
        self.assertFalse(GradeChange.objects.exists())
