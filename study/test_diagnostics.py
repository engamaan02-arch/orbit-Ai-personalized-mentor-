"""Synthetic fixtures only. None of the academic decisions here leave the test DB."""

from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils.timezone import localdate

from .content import decide
from .diagnostic_policy import defaults
from .diagnostic_report import current, report
from .diagnostics import pool, preparation, select, sequence, transition
from .imports import commit
from .models import (
    AcademicSource,
    Attempt,
    DiagnosticPolicy,
    DiagnosticSession,
    Mistake,
    Profile,
    Question,
)
from .regrade import correct
from .regrade import preview as impact
from .syllabus import load, parse
from .test_content import payload, sample
from .test_graph import ROOT


class DiagnosticFixture:
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.u = User.objects.create_user("student")
        cls.staff = User.objects.create_superuser("reviewer")
        Profile.objects.create(user=cls.u, name="Student")

    def setUp(self):
        self.client.force_login(self.u)

    def start(self, mode="Demo", **kw):
        r = self.client.post("/diagnostics/", dict(workspace=mode, **kw))
        self.assertEqual(r.status_code, 302)
        self.s = self.u.diagnostics.latest("pk")
        self.url = r.url
        return self.s

    def submit(self, correct=True, confidence="", action="submit"):
        a = self.u.attempt_set.get(submitted=None)
        self.quiz = f"/quiz/{a.pk}/"
        i = a.question.key if correct else (a.question.key + 1) % 4
        post = dict(
            answer=a.option_order.index(i),
            confidence=confidence,
            revision=a.revision,
            action=action,
        )
        r = self.client.post(self.quiz, post)
        self.assertEqual(r.status_code, 302)
        self.s.refresh_from_db()
        return a

    def move(self, command="next"):
        r = self.client.post(self.url, dict(command=command, revision=self.s.revision))
        self.assertEqual(r.status_code, 302)
        self.s.refresh_from_db()

    def run_session(self, answer=lambda item: True):
        for _ in range(12):
            if self.s.ended:
                return self.s.snapshot
            item = self.s.items.last()
            self.submit(answer(item), "Fully confident")
            self.move()
        self.fail("Diagnostic did not stop")


class Diagnostics(DiagnosticFixture, TestCase):
    def test_optional_preparation(self):
        p = dict(
            name="Test",
            language="English",
            minutes=45,
            physics_confidence="Low",
            priorities="Practice",
        )
        self.client.post("/settings/", p | dict(exam_year=1900))
        self.u.refresh_from_db()
        self.assertIsNone(self.u.profile.exam_year)
        self.client.post("/settings/", p | dict(exam_year=2027))
        self.u.refresh_from_db()
        self.assertEqual(preparation(self.u)["confidence"]["Physics"], "Low")
        self.assertFalse(self.u.attempt_set.exists())

    def test_config_is_append_only(self):
        p = DiagnosticPolicy.objects.create(version="one")
        with self.assertRaises(ValidationError):
            p.save()
        with self.assertRaises(ValidationError):
            DiagnosticPolicy.objects.create(
                version="two", rules=defaults() | dict(probes=-1)
            )
        self.start(questions=1)
        DiagnosticPolicy.objects.create(version="three")
        self.s.refresh_from_db()
        self.assertEqual(self.s.config["version"], "one")
        self.assertEqual(self.s.config["rules"]["questions"], [1, 1, 1])
        self.assertEqual(p.rules["questions"], [3, 3, 3])

    def test_demo_stable_choice_and_exposure(self):
        self.start()
        q = pool(self.s)
        a = select(self.s, [], q, 999)
        b = select(self.s, [], list(reversed(q)), 999)
        self.assertEqual(a, b)
        f = self.run_session()
        self.assertEqual(len(f["strengths"]), 3)
        self.assertEqual(f["independent"], 6)
        self.assertEqual({s["assessed"] for s in f["subjects"]}, {1})
        self.assertEqual(
            len(set(self.s.items.values_list("attempt__family", flat=True))), 6
        )
        self.assertFalse(current(self.u, "Reviewed"))
        self.assertFalse(pool(self.s))
        self.start()
        self.assertEqual(self.s.state, "Partial")
        self.assertEqual(len(self.s.snapshot["unknown"]), 3)

    def test_guess_skip_unknown(self):
        self.start()
        self.submit(confidence="Guess")
        self.move()
        self.submit(action="skip")
        self.move()
        self.submit(action="unknown")
        self.move("finish")
        d = self.s.snapshot
        self.assertEqual(
            d["outcomes"], dict(Correct=1, Unknown=1, Skipped=1, Incorrect=0)
        )
        self.assertEqual(d["independent"], 0)
        self.assertFalse(d["weak"])
        self.assertEqual(
            {f["state"] for f in d["findings"].values()}, {"Insufficient evidence"}
        )
        self.assertContains(self.client.get(self.url), "Possible guessing")

    def test_pause_conflict_resume_duplicate_and_feedback_guard(self):
        self.start()
        a = self.u.attempt_set.get()
        url = f"/quiz/{a.pk}/"
        self.assertNotContains(self.client.get(url), a.question.explanation)
        data = dict(revision=0, answer=0, action="save", confidence="Unsure")
        self.assertEqual(self.client.post(url, data).json()["revision"], 1)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.client.post(url, data | dict(action="pause", revision=1, answer=1))
        self.s.refresh_from_db()
        self.assertEqual(self.s.state, "Paused")
        self.assertIsNone(self.s.items.get().clock)
        self.assertEqual(
            self.client.post(url, data | dict(revision=2)).status_code, 409
        )
        self.move("resume")
        self.assertContains(self.client.get(url), 'value="Unsure" selected')
        self.submit(False)
        self.assertEqual(
            self.client.post(url, data | dict(action="submit")).url, self.url
        )
        self.assertEqual(self.client.get(url).url, self.url)
        self.assertEqual(self.client.get("/review/").url, "/diagnostics/")
        self.assertEqual(Mistake.objects.count(), 1)
        rev = self.s.revision
        self.move()
        transition(self.u, self.s.pk, "next", rev)
        self.assertEqual(self.s.items.count(), 2)
        self.move("cancel")
        self.assertEqual(self.s.state, "Cancelled")
        self.assertContains(self.client.get(url), a.question.explanation)
        self.assertFalse(self.u.attempt_set.filter(submitted=None).exists())
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(len(self.client.get("/export/").json()["diagnostic_items"]), 2)
        self.start()
        self.assertEqual(self.u.diagnostics.count(), 2)

    def test_heartbeat_bounds_refresh_tabs_and_pause(self):
        self.start()
        item = self.s.items.get()
        url = f"/quiz/{item.attempt_id}/"
        origin = item.clock
        pulse = dict(action="heartbeat")
        with patch("study.diagnostics.now") as clock:
            clock.return_value = origin + timedelta(seconds=10)
            for _ in range(2):
                self.assertEqual(self.client.post(url, pulse).status_code, 200)
            clock.return_value += timedelta(seconds=5)
            self.client.get(url)
            clock.return_value += timedelta(hours=2)
            self.client.post(url, pulse)
            self.move("pause")
            clock.return_value += timedelta(hours=1)
            self.assertEqual(self.client.post(url, pulse).status_code, 409)
            self.move("resume")
            clock.return_value += timedelta(seconds=4)
            self.submit()
        item.refresh_from_db()
        self.assertEqual(item.seconds, 49)
        self.assertEqual(item.attempt.revision, 1)

    def test_paused_practice_conflict_and_preservation(self):
        self.start()
        a = self.s.items.get().attempt
        self.client.post(f"/quiz/{a.pk}/", dict(action="pause", answer=1, revision=0))
        self.s.refresh_from_db()
        rows = self.client.get("/practice/").context["rows"]
        self.assertNotIn(a.question.concept_id, [r["concept"].pk for r in rows])
        q = next(r["question"] for r in rows if r["question"])
        url = self.client.post(f"/start/{q.concept_id}/", dict(item=q.pk)).url
        self.move("resume")
        self.assertEqual(self.s.state, "Paused")
        for _ in range(2):
            self.client.post(url, dict(answer=0, revision=0))
        self.move("resume")
        a.refresh_from_db()
        self.assertEqual(self.s.state, "Running")
        self.assertEqual(a.answer, a.option_order[1])
        self.assertFalse(a.parked)
        self.assertEqual(self.s.items.count(), 1)
        self.assertEqual(self.u.attempt_set.count(), 2)
        self.assertEqual(self.u.attempt_set.get(question=q).revision, 1)

    def test_pause_hides_submitted_results(self):
        self.start()
        a = self.submit(False)
        self.move("pause")
        for url in ("/", "/review/", "/progress/", "/map/"):
            self.assertNotContains(self.client.get(url), a.question.explanation)
        self.assertEqual(self.client.get(self.quiz).url, self.url)
        self.assertEqual(self.client.get("/export/").status_code, 409)

    def test_time_and_question_budget(self):
        self.start(minutes=1)
        self.assertTrue(self.s.ended)
        self.assertIn("Remaining time", self.s.stops[0]["reason"])
        self.start(questions=1)
        self.s.items.update(seconds=600)
        self.submit()
        self.move()
        self.assertEqual(self.s.stops[0]["reason"], "Time budget reached")
        self.assertEqual(self.s.stage, 3)
        self.submit()
        self.move()
        self.assertEqual(self.s.stops[-1]["reason"], "Question budget reached")

    def test_owner_and_staff_only(self):
        self.start()
        path = "/admin/study/diagnosticpolicy/"
        self.assertEqual(self.client.get(path).status_code, 302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get(path + "add/").status_code, 200)
        self.assertEqual(
            self.client.get("/admin/study/diagnosticsession/").status_code, 200
        )
        self.assertEqual(
            self.client.get("/admin/study/diagnosticitem/").status_code, 200
        )

    def test_missing_academic_signoff(self):
        r = self.client.post(
            "/diagnostics/", dict(workspace="Reviewed", academic_ready=True)
        )
        self.assertContains(r, "Academic sign-off")
        self.assertFalse(DiagnosticSession.objects.exists())

    def test_broadly_weak_and_no_confirmation_stock(self):
        self.start()
        f = self.run_session(lambda item: False)
        self.assertEqual(len(f["weak"]), 3)
        self.assertFalse(f["confirmed"])
        self.assertEqual(self.s.state, "Partial")
        self.assertEqual(Mistake.objects.filter(recurrence_of=None).count(), 3)
        self.assertEqual(Mistake.objects.count(), 6)
        self.assertContains(self.client.get(self.url), "Start retest", count=3)


class AcademicFixture(DiagnosticFixture):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.v = load(parse("m.json", (ROOT / "nmc-2026.json").read_bytes()), "fixture")[
            0
        ]
        cls.v.state = "Provisional"
        cls.v.save()
        cls.v.nodes.update(review="Reviewed")
        cls.v.edges.filter(source_id="ohm", target_id="p12-3").update(review="Reviewed")
        cls.rules = defaults()
        cls.rules["weights"]["foundation"] = 0
        DiagnosticPolicy.objects.create(
            version="test-v1", rules=cls.rules, academic_ready=True
        )
        cls.source = AcademicSource.objects.create(
            code="fixture",
            name="Synthetic",
            provider="Test",
            category="Original",
            reference="Test",
            syllabus=cls.v.pk,
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=localdate(),
        )
        rows = [
            sample(
                code=code,
                family=code,
                concept=concept,
                stem="Synthetic " + code + " assessment",
            )
            for concept, codes in [
                ("p12-3", ["alpha", "bravo", "charlie"]),
                ("ohm", ["zulu"]),
                ("mole", ["delta", "echo"]),
                ("cell", ["fox", "golf"]),
            ]
            for code in codes
        ]
        for q in commit("q.json", payload(*rows), "test").question_set.all():
            decide(q.pk, cls.staff, "Approved", "Synthetic fixture only")


class Academic(AcademicFixture, TestCase):
    def test_reviewed_probe_and_confirmation(self):
        self.start("Reviewed")
        f = self.run_session(
            lambda i: i.attempt.question.concept_id not in ("p12-3", "ohm")
        )
        self.assertEqual([p["target"] for p in f["probes"]], ["p12-3"])
        self.assertEqual(f["confirmed"], ["p12-3"])
        self.assertIn("p2-1", f["unknown"])
        self.assertEqual(f["independent"], 8)
        self.assertEqual(Mistake.objects.filter(recurrence_of=None).count(), 2)
        self.assertContains(self.client.get(self.url), "Possible misconception")
        self.assertContains(self.client.get("/map/"), "1 confirmed difficulties")
        self.assertContains(
            self.client.get("/map/" + self.v.pk + "/p12-3/"), "Confirmed difficulty"
        )
        self.assertEqual(
            len(sequence(self.s)),
            len(set(self.u.attempt_set.values_list("family", flat=True))),
        )

    def test_candidate_link_cannot_drive_probe(self):
        self.v.edges.update(review="Candidate")
        self.start("Reviewed")
        f = self.run_session(lambda i: i.attempt.question.concept_id != "p12-3")
        self.assertFalse(f["probes"])
        self.assertIn("ohm", f["unknown"])

    def test_zero_probe_cap(self):
        DiagnosticPolicy.objects.create(
            version="off", academic_ready=True, rules=self.rules | {"probes": 0}
        )
        self.start("Reviewed")
        f = self.run_session(lambda i: i.attempt.question.concept_id != "p12-3")
        self.assertFalse(f["probes"])

    def test_contradiction(self):
        self.start("Reviewed")
        f = self.run_session(
            lambda i: i.stage == 3 or i.attempt.question.concept_id != "p12-3"
        )
        self.assertEqual(f["findings"]["p12-3"]["state"], "Inconsistent performance")
        self.assertEqual(f["confirmed"], [])

    def test_no_rights_or_unreviewed_scope(self):
        self.v.nodes.update(review="Candidate")
        self.start("Reviewed")
        self.assertFalse(self.s.items.exists())
        self.v.nodes.update(review="Reviewed")
        self.source.verified = False
        self.source.save()
        self.start("Reviewed")
        self.assertFalse(self.s.items.exists())
        self.assertEqual(self.s.state, "Partial")

    def test_regrading_preserves_snapshot(self):
        self.start("Reviewed")
        old = self.run_session(lambda i: i.attempt.question.concept_id != "p12-3")
        a = Attempt.objects.get(question__code="alpha")
        q = a.question
        token = impact(q, a.answer)[1]
        for _ in range(2):
            correct(q.pk, self.staff, a.answer, "fixture", "fixture", token, True)
        self.s.refresh_from_db()
        self.assertEqual(old, self.s.snapshot)
        self.assertTrue(self.s.outdated)
        self.assertFalse(current(self.u, "Reviewed")["confirmed"])
        self.assertEqual(
            report(self.s)["findings"]["p12-3"]["state"], "Inconsistent performance"
        )
        self.assertEqual(
            Mistake.objects.filter(status="Correction assigned").count(), 1
        )
        self.assertContains(
            self.client.get(self.url + "?snapshot=1"), "Confirmed difficulty"
        )
        self.assertNotContains(self.client.get(self.url), "Confirmed difficulty")
        q = Question.objects.get(code="charlie")
        correct(q.pk, self.staff, None, "invalid", "", impact(q, None)[1], True)
        self.assertEqual(len(report(self.s)["excluded"]), 1)
        self.assertEqual(a.changes.count(), 1)

    def test_candidates(self):
        self.source.code = "pilot-candidates"
        self.source.category = "AI candidate"
        self.source.save()
        raw = Path("examples/diagnostic_candidates.csv").read_bytes()
        batch = commit("pilot.csv", raw, "fixture")
        self.assertEqual(
            batch.question_set.filter(state="Pending", authoring="AI").count(), 9
        )

    def test_revocation_after_delivery(self):
        self.start("Reviewed")
        a = self.u.attempt_set.get()
        self.source.verified = False
        self.source.save()
        self.client.post(f"/quiz/{a.pk}/", dict(answer=0, revision=0))
        a.refresh_from_db()
        self.s.refresh_from_db()
        self.assertTrue(a.invalid)
        self.assertFalse(a.independent)
        self.assertEqual(self.s.state, "Partial")
        self.assertIn("eligibility changed", self.s.stops[-1]["reason"])
        self.assertFalse(Mistake.objects.exists())

    def test_previously_seen_shape_is_excluded(self):
        self.start("Reviewed")
        q = self.s.items.get().attempt.question
        other = Question.objects.get(code="bravo")
        Question.objects.filter(pk=other.pk).update(shape=q.shape)
        self.assertNotIn(other, pool(self.s))
        self.assertNotIn(q, pool(self.s))
        Question.objects.filter(pk=other.pk).update(shape="different", family=q.family)
        self.assertNotIn(other, pool(self.s))

    def test_allocation_and_reserved_inventory(self):
        rules = self.rules | dict(allocation=dict(Physics=1, Chemistry=0, Biology=1))
        DiagnosticPolicy.objects.create(
            version="subset", academic_ready=True, rules=rules
        )
        Question.objects.filter(code="fox").update(state="Disputed")
        Question.objects.filter(code="golf").update(reserved=True, purpose="Mock")
        self.start("Reviewed")
        data = self.run_session()
        self.assertEqual(set(data["findings"]), {"p12-3"})
        self.assertEqual(self.s.state, "Partial")
        self.assertIn("cell", data["unknown"])

    def test_bounded_probe_and_missing_families(self):
        Question.objects.filter(code="zulu").update(state="Pending")
        self.start("Reviewed")
        f = self.run_session(lambda i: i.attempt.question.concept_id != "p12-3")
        self.assertFalse(f["probes"])
        self.assertIn("reviewed prerequisite", self.s.stops[1]["reason"])

    def test_future_context_and_later_evidence(self):
        import json

        from .diagnostic_report import diagnostic_state
        from .engine import grade

        self.start("Reviewed")
        self.assertNotIn("profile", diagnostic_state(self.u, "Reviewed"))
        self.submit(False)
        self.move("finish")
        stored = self.s.snapshot
        data = diagnostic_state(self.u, "Reviewed")
        json.dumps(data)
        self.assertTrue(data["recommendations"][0]["issue"])
        q = Question.objects.get(code="bravo")
        a = Attempt.objects.create(
            user=self.u, question=q, workspace="Reviewed", family=q.family, answer=q.key
        )
        grade(a)
        self.assertNotIn("p12-3", current(self.u, "Reviewed")["weak"])
        self.s.refresh_from_db()
        self.assertEqual(self.s.snapshot, stored)
        self.assertEqual(len(stored["weak"]), 1)

    def test_readiness_and_admin_policy_activation(self):
        import json

        from .diagnostics import policy, readiness

        path = "/admin/study/diagnosticpolicy/"
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(path), "Eligible families")
        self.assertEqual([r["families"] for r in readiness()["subjects"]], [4, 2, 2])
        self.assertEqual(
            self.client.post(
                path + "add/",
                dict(version="disabled", rules=json.dumps(defaults()), _save="Save"),
            ).status_code,
            302,
        )
        self.assertFalse(policy()["ready"])

    def test_reviewed_session_rejects_different_syllabus(self):
        self.source.syllabus = "other-map"
        self.source.save()
        self.start("Reviewed")
        self.assertFalse(self.s.items.exists())
        self.assertEqual(self.s.state, "Partial")
