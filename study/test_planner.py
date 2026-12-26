"""Synthetic planning acceptance. Never touches a student's database."""

from datetime import datetime, timedelta
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from .models import (
    DailyAvailability,
    Dependency,
    PlannedWork,
    PlanningPolicy,
    PlanningPreferences,
    Profile,
    Question,
    StudyPlan,
)
from .planner import availability, build, schedule
from .planning_rules import defaults, periods
from .regrade import correct, preview
from .test_diagnostics import AcademicFixture, DiagnosticFixture

AT = timezone.make_aware(datetime(2027, 1, 4, 9))
DAY = AT.date()


def job(key, group="Assessment", minutes=30, rank=10, subject="Physics", **kwargs):
    return (
        dict(
            key=key,
            group=group,
            kind=group,
            minutes=minutes,
            priority=rank,
            subject=subject,
            blocks=[],
            requires=None,
            due=None,
        )
        | kwargs
    )


def keys(day):
    return [t["key"] for t in day["rows"] if "key" in t]


class Scheduling(SimpleTestCase):
    def setUp(self):
        self.pref = PlanningPreferences(session_minutes=60)
        self.rules = defaults()
        self.tasks = [
            job("lesson", "Learning", subject="Biology"),
            job("correct", "Correction", rank=60),
            job("test", requires="correct"),
        ] + [
            job(
                "due" + str(i),
                "Revision",
                rank=55 - i,
                due=(AT - timedelta(days=i + 1)).isoformat(),
            )
            for i in range(8)
        ]

    def mixed(self, minutes):
        budget, slots = availability(
            DAY,
            self.pref,
            minutes,
            None,
            self.rules,
            periods("* 09:00-16:00"),
            periods("Mon 11:30-12:00"),
        )
        days, left = schedule(self.tasks, [(DAY, budget, slots)], self.pref, self.rules)
        return days[0], left

    def test_six_hours_mixed_day_and_overdue_pressure(self):
        day, left = self.mixed(360)
        self.assertEqual(
            (day["study"], day["capacity"], day["breaks"], len(left)), (270, 288, 30, 2)
        )
        self.assertIn("lesson", keys(day)[:2])
        self.assertIn("due0", keys(day)[:2])
        self.assertEqual(day, self.mixed(360)[0])
        self.assertTrue(
            all(r["end"] <= "11:30" or r["start"] >= "12:00" for r in day["rows"])
        )

    def test_reduced_two_hours(self):
        d, left = self.mixed(120)
        self.assertEqual((d["study"], d["capacity"], len(left)), (90, 96, 8))
        self.assertEqual(set(keys(d)), {"correct", "lesson", "due0"})

    def test_subject_balance_and_priorities(self):
        tasks = [job("x", rank=15), job("a"), job("b", subject="Chemistry")]
        d = schedule(tasks, [(DAY, 90, [(0, 150)])], self.pref, self.rules)[0][0]
        self.assertEqual(keys(d), ["x", "b", "a"])

    def test_dependent_work_and_duplicate_key(self):
        a = job("a", requires="z", rank=100)
        d = schedule([a, a, job("z")], [(DAY, 60, [(0, 60)])], self.pref, self.rules)[
            0
        ][0]
        self.assertEqual(keys(d), ["z", "a"])

    def test_break_across_short_gap_and_daily_limit(self):
        self.rules["limits"]["Assessment"] = 60
        d = schedule(
            [job(k, minutes=20) for k in "abcd"],
            [(DAY, 100, [(0, 40), (45, 120)])],
            PlanningPreferences(session_minutes=40),
            self.rules,
        )[0][0]
        self.assertEqual(
            (d["study"], d["breaks"], d["rows"][-1]["start"]), (60, 5, "00:50")
        )

    def test_weekends_and_merged_windows(self):
        p = PlanningPreferences(weekend_minutes=100)
        slots = periods("* 08:00-09:00\nSat 08:30-10:00")
        self.assertEqual(
            availability(
                DAY + timedelta(days=5), p, 600, None, self.rules, slots, periods("")
            ),
            (80, [(480, 600)]),
        )
        with self.assertRaises(ValidationError):
            periods("* 24:00-25:00")

    def test_due_at_midnight_and_unschedulable(self):
        t = job("a", due=(AT + timedelta(hours=14, minutes=59, seconds=1)).isoformat())
        days, left = schedule(
            [t, job("big", minutes=70)],
            [(DAY, 90, [(0, 1440)]), (DAY + timedelta(days=1), 90, [(0, 1440)])],
            self.pref,
            self.rules,
        )
        self.assertEqual([keys(d) for d in days], [[], ["a"]])
        self.assertEqual(left[0]["key"], "big")


class Plans(DiagnosticFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.at = AT
        self.enterContext(
            patch("django.utils.timezone.now", side_effect=lambda: self.at)
        )

    def draft(self):
        r = self.client.post("/planner/preview/", {"reason": "Fixture"})
        self.assertContains(r, "Rolling roadmap")
        return r.context["draft"]

    def accept(self, token=None):
        r = self.client.post("/planner/preview/", {"token": token or self.draft()})
        self.assertEqual(r.status_code, 302)
        return StudyPlan.objects.latest("pk")

    def act(self, p, row, command, **kw):
        return self.client.post(
            f"/planner/{p.pk}/action/",
            dict(key=row["key"], stamp=row.get("stamp", ""), command=command, **kw),
        )

    def today(self):
        return self.client.get("/planner/").context["rows"]

    def test_replanning_respects_consumed_limits_and_break(self):
        rules = defaults()
        rules["limits"]["Assessment"] = 2
        PlanningPolicy.objects.create(version="short", rules=rules)
        p = PlanningPreferences.objects.create(user=self.u, session_minutes=2)
        q = Question.objects.get(family="demo-ohm-0")
        self.u.attempt_set.create(
            question=q, family=q.family, submitted=self.at, answer=None
        )
        data = build(self.u, "Demo")
        self.assertEqual(data["spent"], 2)
        self.assertFalse(keys(data["days"][0]))
        self.assertTrue(keys(data["days"][1]))
        PlanningPolicy.objects.create(version="normal")
        first = build(self.u, "Demo")["days"][0]["rows"]
        self.assertEqual((first[0]["kind"], first[1]["start"]), ("Break", "09:10"))
        self.assertEqual(p.break_minutes, 10)

    def test_due_revision_executes_and_preserves_attempt(self):
        q = Question.objects.get(family="demo-ohm-0")
        a = self.u.attempt_set.create(
            question=q,
            family=q.family,
            submitted=self.at - timedelta(days=5),
            answer=q.key,
            correct=True,
            independent=True,
        )
        self.u.attempt_set.filter(pk=a.pk).update(started=a.submitted)
        p = self.accept()
        row = self.today()[0]
        self.assertEqual(row["kind"], "Retention")
        self.assertIn("overdue", row["reasons"])
        response = self.act(p, row, "start")
        attempt = self.u.attempt_set.get(submitted=None)
        self.assertEqual(attempt.learning_context["plan"], p.pk)
        self.assertEqual(
            self.client.post(
                response.url,
                dict(
                    action="submit",
                    revision=0,
                    answer=attempt.option_order.index(attempt.question.key),
                ),
            ).status_code,
            302,
        )
        self.assertEqual(self.act(p, row, "start").status_code, 409)
        self.assertEqual(self.u.attempt_set.count(), 2)
        self.assertNotIn(row["key"], keys(self.accept().snapshot["days"][0]))

    def test_failed_review_creates_one_correction(self):
        q = Question.objects.get(family="demo-ohm-0")
        a = self.u.attempt_set.create(
            question=q,
            family=q.family,
            submitted=self.at - timedelta(days=5),
            answer=q.key,
            correct=True,
            independent=True,
        )
        self.u.attempt_set.filter(pk=a.pk).update(started=a.submitted)
        p = self.accept()
        row = self.today()[0]
        self.assertEqual(row["kind"], "Retention")
        self.assertIn("overdue", row["reasons"])
        response = self.act(p, row, "start")
        attempt = self.u.attempt_set.get(submitted=None)
        self.assertEqual(attempt.learning_context["plan"], p.pk)
        self.assertEqual(
            self.client.post(
                response.url,
                dict(
                    action="submit",
                    revision=0,
                    answer=attempt.option_order.index((attempt.question.key + 1) % 4),
                ),
            ).status_code,
            302,
        )
        self.assertEqual(self.act(p, row, "start").status_code, 409)
        self.assertEqual(self.u.attempt_set.count(), 2)
        self.assertNotIn(row["key"], keys(self.accept().snapshot["days"][0]))
        self.assertEqual(
            sum(r["kind"] == "Corrective learning" for r in self.today()), 1
        )

    def test_expired_window_rejects_preview(self):
        PlanningPreferences.objects.create(user=self.u, windows="* 09:00-09:03")
        token = self.draft()
        self.at += timedelta(minutes=4)
        self.assertEqual(
            self.client.post("/planner/preview/", {"token": token}).status_code, 409
        )
        self.assertFalse(StudyPlan.objects.exists())

    def test_equivalent_regeneration(self):
        first = self.accept()
        self.assertEqual(self.accept(), first)
        self.assertEqual(StudyPlan.objects.count(), 1)

    def test_lock_conflict_zero_day(self):
        plan = self.accept()
        self.act(plan, self.today()[0], "lock")
        self.client.post("/time/", {"minutes": 0})
        data = self.accept().snapshot
        self.assertEqual(len(data["lock_conflicts"]), 1)
        self.assertEqual(data["days"][0]["study"], 0)
        self.assertTrue(data["days"][1]["rows"][0]["locked"])
        for day in data["days"]:
            self.assertLessEqual(day["study"], day["capacity"])

    def test_future_window_and_local_day_boundary(self):
        PlanningPreferences.objects.create(user=self.u, windows="* 09:01-10:00")
        self.at += timedelta(seconds=35)
        p = self.accept()
        self.assertEqual(self.act(p, self.today()[0], "start").status_code, 409)
        token = self.draft()
        self.at += timedelta(days=1)
        self.assertEqual(
            self.client.post("/planner/preview/", {"token": token}).status_code, 409
        )
        self.assertFalse(self.u.attempt_set.exists())

    def test_settings_and_subject_order(self):
        params = dict(
            examination="Test",
            windows="* 08:00-12:00",
            session_minutes=20,
            break_minutes=5,
            subject_order="Physics",
            rest_days="Sun",
        )
        self.assertEqual(
            self.client.post("/planner/settings/", params).status_code, 302
        )
        self.assertEqual(
            build(self.u, "Demo")["days"][0]["rows"][0]["subject"], "Physics"
        )
        self.assertContains(
            self.client.post("/planner/settings/", params | {"rest_days": "Never"}),
            "Choose distinct values",
        )

    def test_day_determinism_rest_and_zero(self):
        self.assertEqual(build(self.u, "Demo"), build(self.u, "Demo"))
        PlanningPreferences.objects.create(user=self.u, rest_days="Mon")
        data = build(self.u, "Demo")
        self.assertEqual(data["days"][0]["capacity"], 0)
        self.assertEqual(len(keys(data["days"][1])), 3)
        self.client.post("/planner/availability/", dict(date=DAY, minutes=5))
        self.assertEqual(build(self.u, "Demo")["days"][0]["capacity"], 4)
        self.client.post("/planner/availability/", dict(date=DAY, minutes=0))
        self.assertFalse(keys(build(self.u, "Demo")["days"][0]))

    def test_overload_deadline(self):
        PlanningPreferences.objects.create(
            user=self.u, exam_date=DAY, syllabus_target=DAY
        )
        DailyAvailability.objects.create(user=self.u, date=DAY, minutes=3)
        d = build(self.u, "Demo")
        self.assertEqual((d["capacity"], d["shortfall"], len(d["deferred"])), (2, 4, 2))
        self.assertEqual(d["target_capacity"], 2)

    def test_stale_and_idempotent_accept(self):
        token = self.draft()
        p = self.accept(token)
        self.assertEqual(self.accept(token), p)
        token = self.draft()
        self.client.post("/time/", dict(minutes=0))
        self.assertEqual(
            self.client.post("/planner/preview/", {"token": token}).status_code, 409
        )
        self.assertEqual(self.act(p, self.today()[0], "start").status_code, 409)
        self.assertFalse(PlannedWork.objects.exists())
        self.assertContains(self.client.get("/planner/"), "inputs changed")
        self.assertFalse(keys(self.accept().snapshot["days"][0]))
        self.assertEqual(StudyPlan.objects.count(), 2)

    def test_missed_day_redistributes(self):
        self.accept()
        self.at += timedelta(days=1)
        DailyAvailability.objects.create(user=self.u, date=self.at.date(), minutes=3)
        d = self.accept().snapshot
        self.assertEqual([len(keys(v)) for v in d["days"]], [1, 2, 0, 0, 0, 0, 0])
        self.assertTrue(all(t["carried"] for v in d["days"] for t in v["rows"]))
        self.assertFalse(self.u.attempt_set.exists())

    def test_protect_history_and_stale_tab(self):
        p = self.accept()
        last = self.today()[-1]
        self.assertEqual(self.act(p, last, "lock").status_code, 302)
        self.assertEqual(self.act(p, last, "defer").status_code, 409)
        self.client.post("/time/", dict(minutes=3))
        updated = self.accept()
        self.assertEqual(keys(updated.snapshot["days"][0]), [last["key"]])
        self.assertEqual(self.act(p, self.today()[0], "defer").status_code, 409)
        self.assertContains(self.client.get(f"/planner/{p.pk}/"), "Historical schedule")

    def test_deferred_today_reappears_tomorrow(self):
        p = self.accept()
        row = self.today()[0]
        self.act(p, row, "defer")
        data = self.accept().snapshot
        self.assertEqual(keys(data["days"][1]), [row["key"]])
        self.at += timedelta(days=1)
        self.accept()
        self.assertEqual(self.today()[0]["status"], "Planned")

    def test_owner_workspace(self):
        p = self.accept()
        self.client.post("/workspace/", {"workspace": "Reviewed"})
        self.assertEqual(self.client.get(f"/planner/{p.pk}/").status_code, 404)
        Profile.objects.create(user=self.staff, name="Other")
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(f"/planner/{p.pk}/").status_code, 404)

    def test_policy_history_and_admin(self):
        p = self.accept()
        path = "/admin/study/planningpolicy/add/"
        self.assertNotEqual(self.client.get(path).status_code, 200)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(path).status_code, 200)
        policy = PlanningPolicy.objects.create(
            version="plan2", rules=defaults() | {"horizon_days": 3}
        )
        with self.assertRaises(ValidationError):
            policy.save()
        with self.assertRaises(ValidationError):
            PlanningPolicy.objects.create(
                version="invalid", rules=defaults() | {"balance": True}
            )
        self.assertEqual(len(build(self.u, "Demo")["days"]), 3)
        self.assertEqual(len(p.snapshot["days"]), 7)

    def test_active_assessment_and_submission(self):
        p = self.accept()
        first, other, *_ = self.today()
        a = self.act(p, first, "start")
        self.assertEqual(a.status_code, 302)
        self.assertEqual(self.act(p, first, "start").url, a.url)
        self.assertEqual(self.act(p, other, "start").status_code, 409)
        self.assertEqual(self.u.attempt_set.count(), 1)
        self.assertEqual(self.accept().snapshot["active"], self.u.attempt_set.get().pk)

    def test_weakness_completion_and_invalidation(self):
        p = self.accept()
        first = self.today()[0]
        response = self.act(p, first, "start")
        attempt = self.u.attempt_set.get()
        q = attempt.question
        self.assertEqual(
            self.client.post(
                response.url,
                dict(
                    revision=0,
                    action="submit",
                    answer=attempt.option_order.index((q.key + 1) % 4),
                ),
            ).status_code,
            302,
        )
        self.at += timedelta(minutes=3)
        updated = self.accept()
        self.assertEqual(updated.snapshot["preserved"][0]["status"], "Submitted")
        self.assertNotIn(first["key"], keys(updated.snapshot["days"][0]))
        self.assertIn("Corrective learning", [r["kind"] for r in self.today()])
        correct(q.pk, self.staff, None, "fixture", "", preview(q, None)[1], True)
        self.assertContains(self.client.get("/planner/"), "inputs changed")
        self.assertNotIn(
            "Corrective learning",
            [r["kind"] for r in self.accept().snapshot["days"][0]["rows"]],
        )
        updated.refresh_from_db()
        self.assertIn(
            "Corrective learning",
            [r["kind"] for r in updated.snapshot["days"][0]["rows"]],
        )

    def test_full_diagnostic_corrective_learning_cycle(self):
        self.start()
        self.submit(False)
        self.move("finish")
        self.at += timedelta(minutes=5)
        p = self.accept()
        rows = self.today()
        correction = next(r for r in rows if r["kind"] == "Corrective learning")
        retest = next(r for r in rows if r["kind"] == "Retest")
        self.assertEqual(self.act(p, retest, "start").status_code, 409)
        self.assertEqual(self.act(p, correction, "start").status_code, 302)
        self.at += timedelta(minutes=8)
        live = next(r for r in self.today() if r["key"] == correction["key"])
        self.assertEqual(self.act(p, live, "complete", minutes=8).status_code, 302)
        self.assertEqual(self.u.attempt_set.count(), 1)
        p = self.accept()
        self.assertNotIn(correction["key"], keys(p.snapshot["days"][0]))
        row = self.today()[0]
        self.assertIn(row["kind"], ["Guided practice", "Retest"])
        self.assertEqual(self.act(p, row, "start").status_code, 302)
        self.submit(True)
        self.at += timedelta(minutes=2)
        if row["kind"] == "Guided practice":
            p = self.accept()
            row = next(r for r in self.today() if r["kind"] == "Retest")
            self.at += timedelta(minutes=2)
            self.assertEqual(self.act(p, row, "start").status_code, 302)
            self.submit(True)
        self.at += timedelta(minutes=3)
        data = self.accept().snapshot
        self.assertTrue(
            any(t["kind"] == "Retention" for d in data["days"] for t in d["rows"])
        )
        self.assertEqual(PlannedWork.objects.filter(status="Completed").count(), 1)

    def test_no_academic_inventory_or_demo_credit(self):
        before = build(self.u, "Reviewed")
        self.assertTrue(before["blocked"])
        self.assertEqual(before["workload"], 0)
        self.start()
        self.submit(False)
        self.move("finish")
        self.assertEqual(before, build(self.u, "Reviewed"))


class ReviewedPlanning(AcademicFixture, TestCase):
    def test_gate_revoked_between_preview_and_start(self):
        self.client.post("/workspace/", {"workspace": "Reviewed"})
        with patch("django.utils.timezone.now", return_value=AT):
            token = self.client.post("/planner/preview/").context["draft"]
            self.assertEqual(
                self.client.post("/planner/preview/", dict(token=token)).status_code,
                302,
            )
            plan = StudyPlan.objects.get()
            key = keys(plan.snapshot["days"][0])[0]
            self.source.can_redistribute = False
            self.source.save()
            self.assertContains(self.client.get("/planner/"), "inputs changed")
            self.assertEqual(
                self.client.post(
                    f"/planner/{plan.pk}/action/", dict(key=key, command="start")
                ).status_code,
                409,
            )
            self.assertFalse(self.u.attempt_set.exists())

    def test_reviewed_prerequisite_unknown(self):
        d = build(self.u, "Reviewed", at=AT)
        row = next(t for t in d["blocked"] if t["code"] == "p12-3")
        self.assertEqual(row["deps"], ["ohm"])
        foundation = next(r for r in d["days"][0]["rows"] if r["code"] == "ohm")
        self.assertIn("reviewed prerequisite", foundation["reasons"])
        self.assertEqual(foundation["state"], "Unassessed")
        self.v.edges.update(review="Candidate")
        self.assertTrue(
            any(
                t["code"] == "p12-3"
                for t in build(self.u, "Reviewed", at=AT)["days"][0]["rows"]
            )
        )

    def test_invalid_placement_and_cycle(self):
        self.v.nodes.filter(concept_id="ohm").update(active=False)
        d = build(self.u, "Reviewed", at=AT)
        self.assertTrue(
            any(
                "Missing reviewed prerequisite placement" in t["blocks"]
                for t in d["blocked"]
            )
        )
        edge = self.v.edges.filter(source_id="ohm", target_id="p12-3").first()
        edge.pk = None
        edge.source_id, edge.target_id = "p12-3", "ohm"
        Dependency.objects.bulk_create([edge])
        self.assertEqual(build(self.u, "Reviewed", at=AT)["workload"], 0)

    def test_linked_lesson_and_permission_revocation(self):
        self.v.nodes.filter(concept_id="ohm").update(
            resource="https://example.org/fixture"
        )
        data = build(self.u, "Reviewed", at=AT)
        self.assertTrue(
            any(t["kind"] == "New concept learning" for t in data["days"][0]["rows"])
        )
        self.source.can_store = False
        self.source.save()
        data = build(self.u, "Reviewed", at=AT)
        self.assertTrue(
            any("Permission restricted" in t["blocks"] for t in data["blocked"])
        )
        self.assertFalse(
            any(t.get("item") for day in data["days"] for t in day["rows"])
        )
