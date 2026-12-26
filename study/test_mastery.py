"""Isolated acceptance scenarios. No specialist approval is implied."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from . import mastery
from . import test_diagnostics as fixtures
from .knowledge import Tree, profiles
from .models import Attempt, LearningEvent, MasteryPolicy, Mistake, Question
from .regrade import correct, preview
from .revision import plan, rank
from .test_diagnostics import DiagnosticFixture

T = datetime(2026, 1, 1, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def event(i, ok=True, purpose="Practice", **kw):
    return (
        dict(
            at=T + i * DAY,
            started=T + i * DAY,
            attempt=i,
            family=str(i),
            correct=ok,
            confidence="",
            purpose=purpose,
            skill="Unclassified",
            difficulty="Unknown",
            independent=True,
            correction=False,
        )
        | kw
    )


class Rules(SimpleTestCase):
    def setUp(self):
        self.p = MasteryPolicy(version="synthetic")

    def run_at(self, *events, day=10):
        return mastery.replay(events, self.p, T + day * DAY)

    def test_unknown_assisted_and_weak(self):
        self.assertEqual(self.run_at()["state"], "Unassessed")
        self.assertEqual(self.run_at(event(0, False))["state"], "Learning")
        self.assertEqual(
            self.run_at(event(0, purpose="Guided", independent=False))["state"],
            "Insufficient evidence",
        )

    def test_d_same_family(self):
        s = self.run_at(event(0), event(1, family="0"), event(2, family="0"))
        self.assertEqual((s["state"], s["families"]), ("Developing", 1))

    def test_skill_and_difficulty(self):
        self.p.rules.update(skills=2, difficulties=2)
        self.assertFalse(self.run_at(event(0), event(1))["sufficient"])
        self.assertTrue(
            self.run_at(
                event(0, skill="Units", difficulty="Easy"),
                event(1, skill="Graph", difficulty="Medium"),
            )["sufficient"]
        )

    def test_delay_from_delivery_and_feedback(self):
        for e in (
            event(3, purpose="Retention", started=T),
            event(0.5, purpose="Retention"),
        ):
            self.assertEqual(self.run_at(event(0), e)["passed"], 0)
        self.assertFalse(
            self.run_at(
                event(0),
                event(2.9, purpose="Guided", independent=False),
                event(3, purpose="Retention"),
            )["retained"]
        )

    def test_b_delayed_failure_and_bounds(self):
        seq = [event(0), event(1), event(4, False, "Retention")]
        s = self.run_at(*seq)
        self.assertEqual(
            (s["failed"], s["interval"], s["state"]), (1, 3, "Conflicting evidence")
        )
        self.assertFalse(s["retained"])
        seq = [event(0)] + [event(i, True, "Retention") for i in (3, 10, 24, 54)]
        self.assertEqual(self.run_at(*seq, day=55)["interval"], 30)
        self.assertEqual(
            self.run_at(*seq, event(84, False, "Retention"), day=85)["interval"], 14
        )

    def test_c_and_e_reopen_requires_two(self):
        seq = [event(0), event(1), event(2, False)]
        self.assertEqual(self.run_at(*seq)["state"], "Conflicting evidence")
        self.assertEqual(
            self.run_at(*seq, event(3, False))["state"], "Weakness reopened"
        )

    def test_skip_and_uncertainty(self):
        self.assertEqual(
            self.run_at(event(0), event(3, purpose="Retention", confidence="Unsure"))[
                "interval"
            ],
            3,
        )
        self.assertEqual(
            self.run_at(event(0), event(3, purpose="Retention", independent=False))[
                "passed"
            ],
            0,
        )

    def test_weighted_consistency(self):
        events = [event(0), event(1, confidence="Unsure")]
        self.assertFalse(self.run_at(*events)["sufficient"])
        self.p.rules["unsure_weight"] = 2
        self.assertTrue(self.run_at(*events)["sufficient"])

    def test_unsatisfied_policy_cannot_extend(self):
        self.p.rules["successes"] = 3
        s = self.run_at(event(0), event(3, purpose="Retention"))
        self.assertFalse(s["retained"])
        self.assertEqual(s["interval"], 3)

    def test_chronological_replay(self):
        a = event(0)
        b = event(3, purpose="Retention")
        self.assertEqual(self.run_at(b, a, b), self.run_at(a, b))

    def test_absolute_delay_boundary(self):
        from zoneinfo import ZoneInfo

        z = ZoneInfo("America/New_York")
        start = datetime(2026, 3, 7, 12, tzinfo=z)
        earlier = event(0, started=start, at=start)
        for hours, count in ((24, 0), (25, 1)):
            delivery = start + timedelta(hours=hours)
            check = event(1, purpose="Retention", started=delivery, at=delivery)
            s = mastery.replay([earlier, check], self.p, delivery)
            self.assertEqual(s["passed"], count)

    def test_exam_floor_and_clock(self):
        self.p.horizon = T + DAY / 2
        self.assertEqual(self.run_at(event(0))["due"], T + DAY)
        with self.assertRaises(ValueError):
            mastery.replay([], self.p, datetime(2026, 1, 1))

    def test_overdue_priority_and_staleness(self):
        early = self.run_at(event(0), event(1), day=2)
        late = self.run_at(event(0), event(1))
        self.assertEqual(late["overdue"], 6)
        self.assertEqual(early["state"], late["state"])
        self.assertGreater(
            rank(late, self.p, T + 10 * DAY)[0], rank(early, self.p, T + 2 * DAY)[0]
        )
        old = self.run_at(event(0), event(1), day=100)
        self.assertFalse(old["sufficient"])
        self.assertEqual(old["correct"], 2)


class Workflow(DiagnosticFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.time = T
        for path in ("django.utils.timezone.now", "study.engine.now"):
            clock = patch(path, side_effect=lambda: self.time)
            clock.start()
            self.addCleanup(clock.stop)

    def state(self):
        return plan(self.u, "Demo")["states"]["ohm"]

    def answer(self, ok=True, skip=False):
        s = self.state()
        self.assertEqual(s["bucket"], "actionable", s)
        url = self.client.post(
            "/revise/ohm/", dict(item=s["question_id"], completed="yes")
        ).url
        a = Attempt.objects.get(submitted=None)
        self.assertNotContains(self.client.get(url), a.question.explanation)
        post = dict(
            revision=0,
            answer=""
            if skip
            else a.option_order.index((a.question.key + int(not ok)) % 4),
        )
        self.client.post(url, post)
        self.client.post(url, post)
        a.refresh_from_db()
        self.assertEqual(a.learning_events.count(), 1)
        return a

    def test_a_cycle_and_later_reopening(self):
        Question.objects.filter(family="demo-ohm-1").update(purpose="Practice")
        # Use the ordinary diagnostic delivery for the first miss.
        q = Question.objects.get(family="demo-ohm-0")
        self.assertEqual(self.state()["state"], "Unassessed")
        url = self.client.post("/start/ohm/", dict(item=q.pk)).url
        a = Attempt.objects.get()
        self.client.post(
            url, dict(revision=0, answer=a.option_order.index((q.key + 1) % 4))
        )
        self.assertEqual(self.state()["state"], "Learning")
        self.answer()
        self.assertIsNotNone(self.state()["last_correction"])
        self.answer()
        self.assertEqual(self.state()["state"], "Independently demonstrated")
        self.assertEqual(self.state()["bucket"], "upcoming")
        self.time += DAY * 3
        self.assertTrue(self.state()["ready"])
        self.answer()
        s = self.state()
        self.assertTrue(s["retained"])
        self.assertEqual(s["interval"], 7)
        self.assertEqual(Mistake.objects.get().status, "Resolved")
        self.assertContains(self.client.get("/learning/ohm/"), "Retained under policy")
        self.time += 7 * DAY
        self.answer(False)
        self.assertTrue(self.state()["conflict"])
        self.answer(False)
        self.assertTrue(self.state()["reopened"])
        self.assertEqual(Mistake.objects.filter(status="Resolved").count(), 1)
        self.assertEqual(
            Mistake.objects.filter(status="Correction assigned").count(), 1
        )
        self.assertEqual(self.state()["required"], "Retest")

    def test_duplicate_start_and_skip(self):
        self.answer()
        s = self.state()
        self.assertEqual(
            self.client.post("/revise/ohm/", dict(item=s["question_id"])).status_code,
            409,
        )
        self.time += DAY * 3
        self.answer(skip=True)
        self.assertEqual(self.state()["passed"], 0)
        self.assertFalse(self.state()["ready"])

    def test_skip_keeps_previous_correction_pending(self):
        self.answer(False)
        self.answer()
        self.time += DAY * 3
        self.answer(skip=True)
        self.assertEqual(Mistake.objects.get().status, "Provisionally resolved")
        self.assertEqual(self.state()["failed"], 0)
        self.assertFalse(self.state()["reopened"])

    def test_end_interrupted_revision_releases_slot(self):
        self.answer()
        self.time += 4 * DAY
        url = self.client.post(
            "/revise/ohm/", dict(item=self.state()["question_id"])
        ).url
        a = Attempt.objects.get(submitted=None)
        self.client.post(
            url,
            dict(
                action="save", answer=a.option_order.index(a.question.key), revision=0
            ),
        )
        self.assertContains(self.client.get(url), "End without grading")
        self.client.post(
            url,
            dict(
                action="skip", revision=1, answer=a.option_order.index(a.question.key)
            ),
        )
        a.refresh_from_db()
        self.assertIsNone(a.correct)
        self.assertEqual(self.state()["passed"], 0)
        self.assertTrue(plan(self.u, "Demo")["actionable"])
        self.assertEqual(self.client.get("/practice/").status_code, 200)

    def test_stale_records_preserved(self):
        self.answer()
        before = LearningEvent.objects.get().after
        self.time += 91 * DAY
        self.assertTrue(self.state()["ready"])
        self.assertEqual(self.state()["correct"], 1)
        self.assertEqual(LearningEvent.objects.get().after, before)

    def test_revision_owner_and_interruption(self):
        first = self.answer()
        self.time += DAY * 4
        s = self.state()
        url = self.client.post("/revise/ohm/", dict(item=s["question_id"])).url
        self.assertEqual(
            self.client.get("/learning/").context["data"]["active"],
            Attempt.objects.get(submitted=None).pk,
        )
        self.assertEqual(
            self.client.post("/revise/ohm/", dict(item=s["question_id"])).status_code,
            409,
        )
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.post(url, dict(revision=0, answer=0)).status_code, 404
        )
        self.assertEqual(first.learning_events.count(), 1)

    def test_g_invalidate_history(self):
        a = self.answer()
        old = LearningEvent.objects.get().after
        q = a.question
        token = preview(q, None)[1]
        for _ in range(2):
            correct(q.pk, self.staff, None, "Synthetic void", "", token, True)
        self.assertEqual(self.state()["state"], "Unassessed")
        self.assertEqual(LearningEvent.objects.count(), 2)
        self.assertEqual(LearningEvent.objects.first().after, old)
        self.assertIsNone(self.state()["due"])

    def test_policy_activation_and_permissions(self):
        self.answer()
        p = MasteryPolicy(version="two")
        p.rules["intervals"] = [1, 5]
        p.save()
        self.assertEqual(self.state()["interval"], 1)
        self.assertEqual(LearningEvent.objects.get().policy, "evidence-v1")
        with self.assertRaises(ValidationError):
            p.save()
        p = MasteryPolicy(version="bad")
        p.rules["intervals"] = [3, 1]
        with self.assertRaises(ValidationError):
            p.save()
        url = "/admin/study/masterypolicy/add/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_h_workspace_and_owner(self):
        self.answer()
        self.assertEqual(mastery.states(self.u, "Reviewed")["ohm"]["independent"], 0)
        self.assertEqual(mastery.states(self.staff, "Demo")["ohm"]["independent"], 0)
        self.assertEqual(len(self.client.get("/export/").json()["learning_events"]), 1)

    def test_paused_results_private(self):
        self.start()
        a = self.submit(False)
        self.move("pause")
        code = a.question.concept_id
        self.assertEqual(plan(self.u, "Demo")["states"][code]["bucket"], "blocked")
        self.assertNotContains(self.client.get(f"/learning/{code}/"), "Check #")


class Reviewed(fixtures.AcademicFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.client.post("/workspace/", dict(workspace="Reviewed"))
        q = Question.objects.get(code="zulu")
        url = self.client.post("/revise/ohm/", dict(item=q.pk)).url
        a = Attempt.objects.get()
        self.client.post(url, dict(revision=0, answer=a.option_order.index(q.key)))

    def state(self):
        return plan(self.u, "Reviewed")["states"]["ohm"]

    def test_f_missing_retention(self):
        s = self.state()
        self.assertEqual(s["independent"], 1)
        self.assertEqual(s["bucket"], "blocked")
        self.assertIn("No fresh eligible retention question", s["blocks"])
        self.assertTrue(s["mapped"])

    def test_coverage_and_revocation(self):
        tree = Tree(self.v)
        data = profiles(tree, self.u, "Reviewed")
        self.assertEqual(tree.coverage(data)["unassessed"], len(data) - 1)
        self.assertEqual(data["ohm"]["learning"]["state"], "Developing")
        self.source.can_store = False
        self.source.save()
        self.assertEqual(self.state()["state"], "Unassessed")
        self.assertEqual(
            profiles(tree, self.u, "Reviewed")["ohm"]["learning"]["independent"], 0
        )

    def test_diagnostic_revocation_and_snapshot(self):
        self.start("Reviewed")
        self.run_session()
        snapshot = self.s.snapshot
        self.source.verified = False
        self.source.save()
        self.assertContains(
            self.client.get(self.url + "?snapshot=1"), "eligibility changed"
        )
        self.assertEqual(self.client.get(self.url).context["data"]["independent"], 0)
        self.s.refresh_from_db()
        self.assertEqual(snapshot, self.s.snapshot)

    def test_mapping_rejection(self):
        self.v.nodes.filter(concept_id="ohm").update(review="Rejected")
        self.assertFalse(self.state()["mapped"])
        self.assertIsNone(self.state()["due"])

    def test_g_correct_key(self):
        q = Question.objects.get(code="zulu")
        key = (q.key + 1) % 4
        token = preview(q, key)[1]
        correct(q.pk, self.staff, key, "Fixture change", "Synthetic only", token, True)
        self.assertEqual(self.state()["state"], "Learning")
        self.assertEqual(self.state()["required"], "Retest")
        self.assertEqual(LearningEvent.objects.count(), 2)
