"""Explicit test-only PostgreSQL measurements. Never run on managed data."""

from datetime import timedelta
from statistics import median
from time import perf_counter

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils.timezone import localtime

from . import coaching, mastery, planner, revision
from .mastery_benchmark import dataset
from .models import Attempt, DiagnosticPolicy, Enrollment
from .postgres_checks import local_only
from .test_coaching import upload


class Benchmarks(TestCase):
    def test_read_paths(self):
        local_only()
        DiagnosticPolicy.objects.create(version="synthetic", academic_ready=True)
        u, _, questions = dataset(100)
        at = localtime().replace(hour=9, minute=0, second=0, microsecond=0)
        course = Enrollment.objects.create(
            user=u,
            workspace="Reviewed",
            provider="Fixture",
            category="Online",
            batch="Sample",
            subjects="Physics",
        )
        rows = []
        for index in range(100):
            start = at + timedelta(days=index % 7, minutes=30 * (index // 7))
            rows.append(
                dict(
                    external=f"item-{index}",
                    kind="Homework" if index % 2 else "Live",
                    subject="Physics",
                    title=f"Session {index}",
                    start=start.isoformat(),
                    end=(start + timedelta(minutes=25)).isoformat(),
                    minutes=25,
                )
            )
        upload(course, *rows)
        attempts = Attempt.objects.filter(user=u, workspace="Reviewed")
        pk = attempts.first().pk
        print(
            "questions, attempts, activities",
            len(questions),
            attempts.count(),
            course.activities.count(),
        )

        def measure(label, run):
            self.assertTrue(run())
            times = []
            queries = []
            for _ in range(5):
                with CaptureQueriesContext(connection) as captured:
                    start = perf_counter()
                    run()
                    times.append((perf_counter() - start) * 1000)
                queries.append(len(captured))
            print(label, round(median(times), 2), "ms SQL", queries)

        measure(
            "assessment",
            lambda: attempts.select_related("question", "effective", "target").get(
                pk=pk
            ),
        )
        measure("mastery", lambda: mastery.states(u, "Reviewed", at=at))
        measure("revision", lambda: revision.plan(u, "Reviewed", at=at))
        measure("planner", lambda: planner.build(u, "Reviewed", at=at))
        measure("schedule", lambda: list(coaching.records(u, "Reviewed")))
