import json
from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from . import coaching
from .mastery import states
from .models import CoachingLog, DailyAvailability, Enrollment, Question, StudyPlan
from .planner import build
from .test_diagnostics import AcademicFixture, DiagnosticFixture
from .test_planner import AT


def row(key="live", start=0, length=180, **kwargs):
    return (
        dict(
            external=key,
            kind="Live",
            title=key,
            subject="Physics",
            minutes=length,
            start=(AT + timedelta(minutes=start)).isoformat(),
            end=(AT + timedelta(minutes=start + length)).isoformat(),
        )
        | kwargs
    )


def upload(course, *rows):
    raw = json.dumps(rows)
    return coaching.confirm(course, course.user, raw, coaching.preview(course, raw))


def items(plan):
    return [r for day in plan["days"] for r in day["rows"] if "key" in r]


class CourseMixin:
    mode = "Demo"

    def setUp(self):
        super().setUp()
        self.enterContext(patch("django.utils.timezone.now", return_value=AT))
        self.c = Enrollment.objects.create(
            user=self.u,
            workspace=self.mode,
            provider="Local",
            batch="A",
            subjects="Physics,Chemistry",
            category="Online",
        )
        self.u.profile.minutes = 360
        self.u.profile.save()
        self.url = f"/coaching/schedule/{self.c.pk}/"
        self.client.post("/workspace/", {"workspace": self.mode})

    def plan(self):
        return build(self.u, self.mode, at=AT)

    def save(self):
        token = self.client.post("/planner/preview/").context["draft"]
        self.assertEqual(
            self.client.post("/planner/preview/", dict(token=token)).status_code, 302
        )
        return StudyPlan.objects.latest("pk")


class Coaching(CourseMixin, DiagnosticFixture, TestCase):
    def test_fixed_cancelled_and_history(self):
        upload(self.c, row())
        day = self.plan()["days"][0]
        self.assertEqual((day["fixed"], day["capacity"]), (180, 144))
        self.assertTrue(all(t["start"] >= "12:00" for t in day["rows"]))
        upload(self.c, row(cancelled=True))
        self.assertEqual(self.plan()["days"][0]["capacity"], 288)
        self.assertFalse(CoachingLog.objects.last().details[0]["before"]["cancelled"])

    def test_conflicts_union_overload(self):
        raw = json.dumps([row(), row("test", 120, 300, kind="Test")])
        self.assertTrue(coaching.preview(self.c, raw)[1]["conflicts"])
        coaching.confirm(self.c, self.u, raw, coaching.preview(self.c, raw))
        d = self.plan()["days"][0]
        self.assertEqual((d["fixed"], d["capacity"]), (420, 0))
        self.assertIn("Coaching exceeds availability by 60 minutes", d["conflicts"])

    def test_recurrence_timezone_midnight(self):
        upload(self.c, row(start=870, length=60, weeks=3))
        days = self.plan()["days"]
        self.assertEqual([d["fixed"] for d in days[:2]], [30, 30])
        self.assertEqual(self.c.activities.count(), 3)
        self.assertEqual(upload(self.c, row(start=870, length=60, weeks=3)), 0)

    def test_bad_input(self):
        for changes in (
            dict(weeks=13),
            dict(minutes=-1),
            dict(start="2027-01-04T09:00"),
            dict(reference="https://example.org/?token=x"),
            dict(subject="Unknown"),
            dict(password="bad"),
        ):
            with self.assertRaises(ValidationError):
                coaching.preview(self.c, json.dumps([row() | changes]))
        with self.assertRaises(ValidationError):
            coaching.preview(self.c, json.dumps([row(), row()]))
        self.assertFalse(self.c.activities.exists())

    def test_preview_reschedule_stale(self):
        raw = json.dumps([row()])
        r = self.client.post(self.url, dict(raw=raw))
        self.assertContains(r, "Confirm schedule")
        self.assertFalse(self.c.activities.exists())
        token = r.context["token"]
        self.assertEqual(
            self.client.post(self.url, dict(raw=raw, token=token)).status_code, 302
        )
        plan = self.save()
        upload(self.c, row(start=240))
        self.assertEqual(
            self.client.post(self.url, dict(raw=raw, token=token)).status_code, 409
        )
        self.assertEqual(self.c.activities.count(), 1)
        self.assertContains(self.client.get("/planner/"), "inputs changed")
        self.assertEqual(plan.snapshot["days"][0]["classes"][0]["start"], "09:00")
        self.assertEqual(
            self.save().snapshot["days"][0]["classes"][0]["start"], "13:00"
        )

    def test_manual_form_and_edit(self):
        data = row(length=30)
        data.update(start="2027-01-04T09:00", end="2027-01-04T09:30")
        preview = self.client.post(self.url, data)
        self.assertContains(preview, "Confirm schedule")
        self.client.post(self.url, {k: preview.context[k] for k in ("raw", "token")})
        a = self.c.activities.get()
        self.assertEqual(a.origin, "Manual")
        self.assertEqual(a.start, AT)
        url = self.url + str(a.pk) + "/"
        response = self.client.post(url, data | dict(cancelled="on"))
        self.client.post(url, {k: response.context[k] for k in ("raw", "token")})
        self.assertTrue(self.c.activities.get().cancelled)

    def test_duplicate_enrollment_case(self):
        response = self.client.post(
            "/coaching/course/",
            dict(
                provider="local",
                batch="a",
                subjects="Physics",
                category="Online",
                active="on",
            ),
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.u.enrollment_set.count(), 1)

    def test_future_absence_keeps_reservation(self):
        upload(self.c, row(start=120, length=30))
        with self.assertRaises(ValidationError):
            coaching.report(self.c.activities.get(), self.u, 1, "Missed")
        self.assertEqual(self.plan()["days"][0]["fixed"], 30)

    def test_score_cannot_move_to_other_subject(self):
        upload(self.c, row("quiz", -70, 60, kind="Test"))
        coaching.report(
            self.c.activities.get(),
            self.u,
            1,
            "Completed",
            result=dict(obtained=2, maximum=100),
        )
        with self.assertRaises(ValidationError):
            upload(self.c, row("quiz", -70, 60, kind="Test", subject="Chemistry"))

    def test_shared_assignment(self):
        other = Enrollment.objects.create(
            user=self.u,
            workspace=self.mode,
            provider="Local",
            batch="B",
            category="Offline",
            subjects="Physics",
        )
        for c in (self.c, other):
            upload(c, row("HW", 0, 30, kind="Homework"))
        self.assertEqual(self.plan()["days"][0]["flexible"], 30)

        coaching.report(other.activities.get(), self.u, 1, "Completed")
        self.assertEqual(self.plan()["days"][0]["flexible"], 0)

    def test_catch_up_progress_without_fixed_double_count(self):
        upload(self.c, row(start=-90, length=60))
        a = self.c.activities.get()
        coaching.report(a, self.u, 1, "Missed")
        coaching.report(a, self.u, 2, "Completed")
        self.assertEqual(self.plan()["days"][0]["fixed"], 0)
        self.assertTrue(CoachingLog.objects.filter(action="Student report").exists())

    def test_owner_isolation(self):
        upload(self.c, row())
        a = self.c.activities.get()
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(
            self.client.post(f"/coaching/activity/{a.pk}/", {}).status_code, 404
        )
        self.assertNotContains(self.client.get("/coaching/"), "Local · A")
        with self.assertRaises(PermissionDenied):
            coaching.map_topics(a, self.staff, 1, {"ohm": 50})

    def test_two_missed_sessions(self):
        self.u.profile.minutes = 70
        upload(self.c, row("a", -250, 45), row("b", -200, 45))
        for a in self.c.activities.all():
            coaching.report(a, self.u, 1, "Missed")
        d = self.plan()
        self.assertEqual([v["flexible"] for v in d["days"][:2]], [45, 45])
        self.assertEqual(len({r["key"] for r in items(d) if r.get("coaching")}), 2)
        self.assertEqual(d["coverage"], 0)

    def test_small_daily_budget(self):
        self.u.profile.minutes = 30
        upload(self.c, row("long", -200, 60))
        coaching.report(self.c.activities.get(), self.u, 1, "Missed")
        days = self.plan()["days"]
        self.assertEqual(sum(d["flexible"] for d in days), 60)
        self.assertTrue(all(d["study"] <= d["capacity"] <= 24 for d in days))

    def test_homework_and_overdue(self):
        q = Question.objects.get(family="demo-ohm-0")
        old = AT - timedelta(days=5)
        a = self.u.attempt_set.create(
            question=q,
            family=q.family,
            submitted=old,
            answer=q.key,
            correct=True,
            independent=True,
        )
        self.u.attempt_set.filter(pk=a.pk).update(started=old)
        upload(self.c, row("assignment", -60, 15, kind="Homework"))
        d = self.plan()["days"][0]
        self.assertEqual(d["fixed"], 0)
        self.assertEqual(d["flexible"], 15)
        self.assertTrue(any(r["kind"] == "Retention" for r in d["rows"]))
        self.assertTrue(d["conflicts"])

    def test_planner_completion_preserved(self):
        upload(self.c, row("exercise", -10, 15, kind="Homework"))
        p = self.save()
        first = p.snapshot["days"][0]["rows"][0]
        self.assertEqual(first["kind"], "Homework")
        url = f"/planner/{p.pk}/action/"
        self.assertEqual(
            self.client.post(url, dict(command="start", key=first["key"])).status_code,
            302,
        )
        stamp = self.client.get("/planner/").context["rows"][0]["stamp"]
        self.assertEqual(
            self.client.post(
                url, dict(command="complete", key=first["key"], stamp=stamp, minutes=15)
            ).status_code,
            302,
        )
        self.assertEqual(self.c.activities.get().progress, "Completed")
        self.assertFalse(any(t.get("coaching") for t in items(self.save().snapshot)))
        self.assertFalse(self.u.attempt_set.exists())

    def test_external_test(self):
        upload(self.c, row("quiz", -70, 60, kind="Test"))
        a = self.c.activities.get()
        for result in (
            dict(obtained=101, maximum=100),
            dict(obtained=-1, maximum=10),
            dict(
                obtained=3,
                maximum=10,
                subjects={"Physics": {"obtained": 2, "maximum": 10}},
            ),
        ):
            with self.assertRaises(ValidationError):
                coaching.report(a, self.u, 1, "Completed", result=result)
        coaching.report(a, self.u, 1, "Completed", result=dict(obtained=2, maximum=100))
        self.assertEqual(self.plan()["coverage"], 0)
        self.assertIn("diagnostic", self.plan()["coaching"][str(a.pk)][0])
        self.assertFalse(self.c.activities.get().result["verified"])

    def test_isolation_and_progress(self):
        before = build(self.u, "Reviewed")
        upload(self.c, row(start=-300))
        a = self.c.activities.get()
        coaching.report(a, self.u, 1, "Partial", minutes=150)
        self.assertEqual(self.plan()["days"][0]["flexible"], 30)
        coaching.report(a, self.u, 2, "Waived", outcome="Already practiced")
        self.assertEqual(self.plan()["days"][0]["flexible"], 0)
        self.assertEqual(build(self.u, "Reviewed"), before)
        self.assertEqual(CoachingLog.objects.last().actor, self.u)

    def test_coaching_to_retention_and_interruption(self):
        upload(self.c, row(start=-300))
        a = self.c.activities.get()
        coaching.map_topics(a, self.u, 1, {"ohm": 75, "mole": 25})
        coaching.report(a, self.u, 2, "Completed")
        self.assertEqual(self.plan()["coverage"], 0)
        p = self.save()
        t = items(p.snapshot)[0]
        self.assertIn("coaching verification", t["reasons"])
        r = self.client.post(
            f"/planner/{p.pk}/action/", dict(key=t["key"], command="start")
        )
        active = self.u.attempt_set.get()
        upload(self.c, row("later", 180, 30))
        self.assertEqual(self.save().snapshot["active"], active.pk)
        override = DailyAvailability.objects.create(
            user=self.u, date=AT.date(), minutes=0
        )
        self.assertEqual(self.save().snapshot["active"], active.pk)
        override.delete()
        self.assertEqual(
            self.client.post(
                r.url,
                dict(
                    action="submit",
                    revision=0,
                    answer=active.option_order.index(active.question.key),
                ),
            ).status_code,
            302,
        )
        self.assertTrue(states(self.u, "Demo")[t["code"]]["due"])
        updated = self.save().snapshot
        self.assertEqual(updated["coverage"], 1)
        self.assertTrue(any(r["kind"] == "Retention" for r in items(updated)))
        self.assertEqual(len(updated["coaching"][str(a.pk)]), 2)
        hints = updated["coaching"][str(a.pk)]
        self.assertTrue(any("Retention" in h for h in hints))
        self.assertTrue(any("Diagnostic" in h for h in hints))
        upload(self.c, row("other", -110, 30))
        missed = self.c.activities.get(external="other")
        coaching.report(missed, self.u, 1, "Missed")
        final = self.save().snapshot
        self.assertEqual(
            len([r for r in items(final) if r.get("coaching") == missed.pk]), 1
        )
        self.assertEqual(final["coverage"], 1)
        self.assertTrue(
            any(
                w["attempt"] == active.pk and w["status"] == "Submitted"
                for w in final["preserved"]
            )
        )
        self.assertContains(self.client.get("/coaching/"), "Completed")
        academic = build(self.u, "Reviewed")
        self.assertTrue(academic["blocked"])
        self.assertEqual(academic["workload"], 0)


class Reviewed(CourseMixin, AcademicFixture, TestCase):
    mode = "Reviewed"

    def test_admin_review_stale_revision(self):
        upload(self.c, row())
        a = self.c.activities.get()
        coaching.map_topics(a, self.u, 1, {"ohm": 30})
        self.client.force_login(self.staff)
        path = "/admin/study/coachingactivity/"
        self.assertContains(self.client.get(path), f"seen_{a.pk}")
        post = dict(action="review", _selected_action=str(a.pk))
        self.client.post(path, post)
        self.assertFalse(self.c.activities.get().reviewed)
        self.client.post(path, post | {f"seen_{a.pk}": "2"})
        self.assertTrue(self.c.activities.get().reviewed)

    def test_review_required_and_revocation(self):
        upload(self.c, row(start=-300))
        a = self.c.activities.get()
        mapping = {"ohm": 80}
        coaching.map_topics(a, self.u, 1, mapping)
        coaching.report(a, self.u, 2, "Completed")
        self.assertIn("provisional", self.plan()["coaching"][str(a.pk)][0])
        coaching.map_topics(a, self.staff, 3, mapping, True)
        self.assertIn("via Orbit", self.plan()["coaching"][str(a.pk)][0])
        self.source.can_store = False
        self.source.save()
        self.assertIn("No fresh eligible", self.plan()["coaching"][str(a.pk)][0])
        self.assertFalse(
            any("coaching verification" in t["reasons"] for t in items(self.plan()))
        )
        coaching.map_topics(a, self.u, 4, {"cell": 40})
        self.assertFalse(self.c.activities.get().reviewed)
