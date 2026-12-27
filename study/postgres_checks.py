"""Explicit loopback-only PostgreSQL race and populated migration checks."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.test import Client, TransactionTestCase

from . import coaching, mastery, regrade
from .models import (
    Attempt,
    Enrollment,
    GradeChange,
    LearningEvent,
    PlannedWork,
    Question,
    StudyPlan,
)
from .test_coaching import row
from .test_diagnostics import DiagnosticFixture
from .test_planner import AT


def local_only():
    config = connection.settings_dict
    if (
        connection.vendor != "postgresql"
        or config["NAME"] != "test_orbit_lab"
        or config["HOST"] != "127.0.0.1"
        or config["USER"] != "orbit_lab"
        or str(config["PORT"]) != "55432"
    ):
        raise RuntimeError("Use the local PostgreSQL test runner")


class Races(DiagnosticFixture, TransactionTestCase):
    def setUp(self):
        local_only()
        self.setUpTestData()
        self.enterContext(patch("django.utils.timezone.now", return_value=AT))
        super().setUp()
        self.clients = [Client(), Client()]
        for client in self.clients:
            client.force_login(self.u)

    def race(self, func):
        ready = Barrier(2, timeout=10)

        def worker(index):
            try:
                with connection.cursor() as cur:
                    cur.execute("SET lock_timeout='5s'")
                    cur.execute("SELECT pg_backend_pid()")
                    pid = cur.fetchone()[0]
                ready.wait()
                return pid, func(index)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(worker, range(2)))
        self.assertNotEqual(results[0][0], results[1][0])
        return [v for _, v in results]

    def post_twice(self, url, data):
        return self.race(lambda i: self.clients[i].post(url, data).status_code)

    def deliver(self):
        q = Question.objects.get(family="demo-ohm-0")
        url = self.client.post("/start/ohm/", {"item": q.pk}).url
        a = Attempt.objects.get()
        return a, url, dict(answer=a.option_order.index(q.key), revision=0)

    def test_simultaneous_starts(self):
        q = Question.objects.get(family="demo-ohm-0")
        self.assertEqual(self.post_twice("/start/ohm/", {"item": q.pk}), [302, 302])
        self.assertEqual(Attempt.objects.filter(user=self.u, submitted=None).count(), 1)

    def test_submission(self):
        a, url, data = self.deliver()
        self.assertCountEqual(self.post_twice(url, data), [200, 302])
        a.refresh_from_db()
        self.assertTrue(a.correct)
        self.assertEqual(a.revision, 1)
        self.assertEqual(a.learning_events.count(), 1)

    def test_duplicate_evidence(self):
        a, url, data = self.deliver()
        self.client.post(url, data)
        a.refresh_from_db()
        self.race(
            lambda i: mastery.log(Attempt.objects.get(pk=a.pk), event="same-event")
        )
        self.assertEqual(
            LearningEvent.objects.filter(attempt=a, event="same-event").count(), 1
        )

    def test_accept_and_stale_task(self):
        url = "/planner/preview/"
        token = self.client.post(url).context["draft"]
        self.assertEqual(self.post_twice(url, {"token": token}), [302, 302])
        plan = StudyPlan.objects.get()
        task = next(
            t for t in self.client.get("/planner/").context["rows"] if t.get("key")
        )
        data = dict(command="lock", key=task["key"], stamp=task.get("stamp", ""))
        self.assertCountEqual(
            self.post_twice(f"/planner/{plan.pk}/action/", data), [302, 409]
        )
        work = PlannedWork.objects.get()
        self.assertTrue(work.locked)
        self.assertEqual(len(work.events), 1)

    def test_course_case(self):
        def enroll(i):
            return (
                self.clients[i]
                .post(
                    "/coaching/course/",
                    dict(
                        provider=["Local", "LOCAL"][i],
                        batch="A",
                        subjects="Physics",
                        category="Online",
                        active="on",
                    ),
                )
                .status_code
            )

        self.assertCountEqual(self.race(enroll), [302, 400])
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_import_and_progress(self):
        course = Enrollment.objects.create(
            user=self.u,
            workspace="Demo",
            provider="Local",
            batch="A",
            subjects="Physics",
            category="Online",
        )
        raw = json.dumps([row()])
        expected = coaching.preview(course, raw)

        def write(fn):
            try:
                fn()
                return "updated"
            except ValidationError as exc:
                if "changed" not in str(exc).lower():
                    raise
                return "stale"

        self.assertCountEqual(
            self.race(
                lambda i: write(lambda: coaching.confirm(course, self.u, raw, expected))
            ),
            ["updated", "stale"],
        )
        activity = course.activities.get()
        revision = activity.revision
        self.assertCountEqual(
            self.race(
                lambda i: write(
                    lambda: coaching.report(
                        activity, self.u, revision, "Partial", 10 + i
                    )
                )
            ),
            ["updated", "stale"],
        )
        activity.refresh_from_db()
        self.assertEqual(activity.revision, revision + 1)
        self.assertIn(activity.done, [10, 11])

    def test_invalidation(self):
        a, url, data = self.deliver()
        self.client.post(url, data)
        token = regrade.preview(a.question, None)[1]
        results = self.race(
            lambda i: (
                regrade.correct(
                    a.question_id,
                    self.staff,
                    None,
                    "Synthetic withdrawal",
                    "",
                    token,
                    True,
                ).pk
            )
        )
        self.assertEqual(results[0], results[1])
        a.refresh_from_db()
        self.assertTrue(a.invalid)
        self.assertFalse(a.independent)
        self.assertEqual(GradeChange.objects.filter(attempt=a).count(), 1)
        self.assertEqual(a.learning_events.count(), 2)


class PopulatedUpgrade(TransactionTestCase):
    def test_predecessors(self):
        from django.db.migrations.executor import MigrationExecutor
        from django.utils.timezone import now

        local_only()
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA rehearsal")
            cursor.execute("SET search_path TO rehearsal")
            try:

                def migrate(name):
                    executor = MigrationExecutor(connection)
                    targets = [
                        ("study", name),
                        ("auth", "0012_alter_user_first_name_max_length"),
                    ]
                    executor.migrate(targets)
                    return executor.loader.project_state(targets).apps.get_model

                model = migrate("0004_dailyavailability")
                u = model("auth", "User").objects.create(username="synthetic")
                concept = model("study", "Concept").objects.create(code="legacy")
                q = model("study", "Question").objects.create(
                    concept=concept,
                    family="old",
                    stem="Old",
                    key=1,
                    options=list("abcd"),
                    purpose="Diagnostic",
                    state="Demo",
                )
                a = model("study", "Attempt").objects.create(
                    user=u, question=q, family=q.family
                )
                model = migrate("0007_diagnostics")
                self.assertEqual(
                    model("study", "Question").objects.get(pk=q.pk).reference_id,
                    "orbit-demo",
                )
                s = model("study", "DiagnosticSession").objects.create(
                    user_id=u.pk,
                    workspace="Demo",
                    config={},
                    state="Paused",
                    paused=now(),
                )
                model("study", "DiagnosticItem").objects.create(
                    session=s, attempt_id=a.pk, stage=1, position=1, selection={}
                )
                model = migrate("0011_coaching")
                parked = model("study", "Attempt").objects.get(pk=a.pk)
                self.assertTrue(parked.parked)
                self.assertEqual((parked.question_id, parked.user_id), (q.pk, u.pk))
                connection.check_constraints()
            finally:
                cursor.execute("RESET search_path")


class Transfer(TransactionTestCase):
    def test_sqlite_fixture(self):
        import subprocess
        import sys
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from django.apps import apps
        from django.contrib.auth import authenticate
        from django.contrib.auth.models import User
        from django.core.management import call_command

        from .models import CoachingLog, DiagnosticSession
        from .postgres_fixture import snapshot

        local_only()
        self.assertFalse(User.objects.exists())
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            subprocess.run(
                [sys.executable, "-m", "study.postgres_fixture", str(path)], check=True
            )
            expected = json.loads(path.read_text())
            call_command("loaddata", str(path), verbosity=0)
        connection.check_constraints()
        actual = snapshot()
        self.assertEqual(len(expected), len(actual))
        for before, after in zip(expected, actual, strict=True):
            # Never print hashes, credentials or stored evidence on a mismatch.
            if json.dumps(before, sort_keys=True) != json.dumps(after, sort_keys=True):
                fields = [
                    k
                    for k, v in before["fields"].items()
                    if after["fields"].get(k) != v
                ]
                self.fail(f"Mismatch {before['model']} {before['pk']} fields {fields}")
        self.assertTrue(DiagnosticSession.objects.get().outdated)
        self.assertTrue(
            Attempt.objects.filter(
                question__purpose="Retention", due__isnull=False
            ).exists()
        )
        self.assertTrue(CoachingLog.objects.exists())
        self.assertTrue(GradeChange.objects.exists())
        self.assertIsNotNone(
            authenticate(username="bench-6", password="synthetic-fixture-only")
        )
        sequences = 0
        with connection.cursor() as cur:
            for model in [
                User,
                *apps.get_app_config("study").get_models(include_auto_created=True),
            ]:
                table = model._meta.db_table
                pk = model._meta.pk
                if not pk.auto_created and not pk.get_internal_type().endswith(
                    "AutoField"
                ):
                    continue
                cur.execute("SELECT pg_get_serial_sequence(%s,%s)", [table, pk.column])
                seq = cur.fetchone()[0]
                if seq:
                    cur.execute("SELECT nextval(%s)", [seq])
                    self.assertGreater(
                        cur.fetchone()[0],
                        model.objects.order_by("-pk")
                        .values_list("pk", flat=True)
                        .first()
                        or 0,
                    )
                    sequences += 1
            cur.execute(
                "select count(*) from pg_constraint where connamespace=current_schema()::regnamespace and not convalidated"
            )
            self.assertEqual(cur.fetchone()[0], 0)
            cur.execute(
                "select count(*) from pg_index i join pg_class c on c.oid=i.indrelid where c.relnamespace=current_schema()::regnamespace and not i.indisvalid"
            )
            self.assertEqual(cur.fetchone()[0], 0)
            cur.execute(
                "select count(*) from pg_indexes where schemaname=current_schema() and indexname in ('single_active','single_diagnostic') and indexdef like '%WHERE%'"
            )
            self.assertEqual(cur.fetchone()[0], 2)
        User.objects.create_user("after-transfer")
        print(
            "Transfer",
            len(actual),
            "rows",
            len({r["model"] for r in actual}),
            "populated models",
            sequences,
            "sequences",
        )
