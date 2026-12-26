"""Disposable synthetic benchmark. Invoke as python -m study.diagnostic_benchmark."""

import os
from time import perf_counter

import django
from django.conf import settings

from .graph_benchmark import fixture


def run():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    from django.test.utils import CaptureQueriesContext
    from django.utils.timezone import localdate, now

    from .diagnostic_report import report
    from .diagnostics import (
        begin,
        open_issue,
        pool,
        record,
        select,
        sequence,
        transition,
    )
    from .engine import grade
    from .models import AcademicSource, DiagnosticPolicy, Profile, Question
    from .syllabus import load

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    DiagnosticPolicy.objects.create(version="synthetic", academic_ready=True)
    for size in (100, 500, 1000):
        v = load(fixture(size), "synthetic")[0]
        v.state = "Provisional"
        v.save()
        v.nodes.update(review="Reviewed")
        v.edges.update(review="Reviewed")
        src = AcademicSource.objects.create(
            code=v.pk,
            name="Synthetic",
            category="Original",
            syllabus=v.pk,
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=localdate(),
        )
        keys = list(v.nodes.exclude(concept=None).values_list("concept_id", flat=True))
        inventory = []
        for k in keys:
            for i in range(3):
                code = f"{k}-{i}"
                inventory.append(
                    Question(
                        code=code,
                        concept_id=k,
                        reference=src,
                        syllabus=v.pk,
                        state="Approved",
                        purpose="Diagnostic",
                        reviewed_at=now(),
                        reviewer="fixture",
                        options=list("ABCD"),
                        family=code,
                        stem=code,
                        key=1,
                        shape=code,
                        fingerprint=code,
                        seconds=60,
                    )
                )
        Question.objects.bulk_create(inventory)
        u = User.objects.create_user(v.pk)
        Profile.objects.create(user=u, name="Bench")
        s = begin(u, "Reviewed", version=v.pk)

        def answer():
            i = s.items.select_related("attempt__question").last()
            a = i.attempt
            a.answer = 0 if i.position in (1, 4, 6) else 1
            grade(a, merge=open_issue(a))
            record(i, a)
            s.refresh_from_db()

        for _ in range(3):
            answer()
            s = transition(u, s.pk, "next", s.revision)
        answer()
        with CaptureQueriesContext(connection) as count:
            t = perf_counter()
            items = sequence(s)
            candidates = pool(s)
            selected, details = select(s, items, candidates, 360)
            ms = (perf_counter() - t) * 1000
        assert len(candidates) == size * 3 - 4
        while not s.ended:
            s = transition(u, s.pk, "next", s.revision)
            if not s.ended:
                answer()
        with CaptureQueriesContext(connection) as rc:
            t = perf_counter()
            result = report(s)
            rt = (perf_counter() - t) * 1000
        print(
            f"{size} objectives, {len(candidates)} candidates, {ms:.2f} ms selection / {len(count)} queries, {result['independent']} responses, report {rt:.2f} ms / {len(rc)} queries"
        )


if __name__ == "__main__":
    run()
