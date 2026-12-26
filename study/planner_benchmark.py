"""Reproduce Phase 4A measurements on disposable in-memory data."""

import os
from datetime import timedelta
from time import perf_counter

import django
from django.conf import settings


def run():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    from django.core.management import call_command
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from django.utils.timezone import localtime

    from .mastery_benchmark import dataset
    from .models import DailyAvailability, DiagnosticPolicy, StudyPlan
    from .planner import build

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    DiagnosticPolicy.objects.create(version="synthetic", academic_ready=True)
    at = localtime().replace(hour=9, minute=0, second=0, microsecond=0)
    for size in (100, 500):
        u, _, questions = dataset(size)
        u.profile.minutes = 360
        u.profile.save()

        def measure(name, horizon=7):
            with CaptureQueriesContext(connection) as queries:
                start = perf_counter()
                data = build(u, "Reviewed", at=at, horizon=horizon)
                elapsed = (perf_counter() - start) * 1000
            print(
                size,
                len(questions),
                name,
                round(elapsed, 2),
                len(queries),
                "SQL",
                sum(d["study"] for d in data["days"]),
                "min",
                data["objectives"],
                "objectives",
            )
            return data

        day = measure("daily", 1)
        measure("week")
        for delta in (0, 1):
            StudyPlan.objects.create(
                user=u,
                workspace="Reviewed",
                day=at.date() - timedelta(days=delta),
                generation=1,
                policy=day["policy"],
                snapshot=day,
                reason="Synthetic",
            )
            if delta == 0:
                DailyAvailability.objects.create(user=u, date=at.date(), minutes=120)
                measure("replan")
            else:
                measure("backlog")


if __name__ == "__main__":
    run()
