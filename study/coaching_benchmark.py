"""Reproduce Phase 4B measurements on disposable in-memory data."""

import os
from datetime import timedelta
from time import perf_counter

import django
from django.conf import settings


def run():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    import json

    from django.core.management import call_command
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from django.utils.timezone import localtime

    from . import coaching, revision
    from .coaching_plan import project
    from .mastery_benchmark import dataset
    from .models import DiagnosticPolicy, Enrollment, PlanningPreferences
    from .planner import build

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    DiagnosticPolicy.objects.create(version="synthetic", academic_ready=True)
    at = localtime().replace(hour=9, minute=0, second=0, microsecond=0)

    user, _, _ = dataset(100)
    user.profile.minutes = 360
    user.profile.save()
    course = Enrollment.objects.create(
        user=user,
        workspace="Reviewed",
        provider="Fixture",
        category="Online",
        batch="Sample",
        subjects="Physics",
    )

    def measure(name, fn):
        with CaptureQueriesContext(connection) as queries:
            start = perf_counter()
            value = fn()
            elapsed = (perf_counter() - start) * 1000
        print(name, round(elapsed, 2), "ms", len(queries), "SQL")
        return value

    rows = []
    for i in range(100):
        start = at + timedelta(days=i % 7, minutes=30 * (i // 7))
        rows.append(
            dict(
                external=f"item-{i}",
                kind="Homework" if i % 2 else "Live",
                subject="Physics",
                title=f"Session {i}",
                start=start.isoformat(),
                end=(start + timedelta(minutes=25)).isoformat(),
                minutes=25,
            )
        )
    raw = json.dumps(rows)
    expected = measure("preview", lambda: coaching.preview(course, raw))
    measure("confirm", lambda: coaching.confirm(course, user, raw, expected))
    measure("schedule", lambda: list(coaching.records(user, "Reviewed")))
    source = revision.plan(user, "Reviewed", at=at)
    tasks = []
    measure(
        "backlog projection",
        lambda: project(
            user, "Reviewed", at, 7, PlanningPreferences(user=user), tasks, source
        ),
    )
    assert len(tasks) == 50
    measure("week", lambda: build(user, "Reviewed", at=at))
    raw = json.dumps([rows[0] | dict(cancelled=True)])
    coaching.confirm(course, user, raw, coaching.preview(course, raw))
    measure("replan", lambda: build(user, "Reviewed", at=at))


if __name__ == "__main__":
    run()
