"""Disposable synthetic benchmark. Invoke as python -m study.mastery_benchmark."""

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

    from .engine import grade
    from .knowledge import Tree, profiles
    from .mastery import states
    from .models import AcademicSource, Attempt, DiagnosticPolicy, Profile, Question
    from .revision import plan
    from .syllabus import load

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    DiagnosticPolicy.objects.create(version="synthetic", academic_ready=True)
    for size in (100, 500):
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
                        purpose=["Diagnostic", "Practice", "Retention"][i],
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
        from datetime import timedelta

        from django.db import transaction

        stamp = now() - timedelta(days=5)
        Attempt.objects.bulk_create(
            [
                Attempt(
                    user=u,
                    question=q,
                    workspace="Reviewed",
                    family=q.family,
                    submitted=stamp,
                    answer=1,
                    correct=True,
                    independent=True,
                )
                for q in inventory
                if q.purpose != "Retention"
            ]
        )
        u.attempt_set.update(started=stamp)

        def measure(name, fn):
            with CaptureQueriesContext(connection) as queries:
                t = perf_counter()
                fn()
                elapsed = (perf_counter() - t) * 1000
            print(size, name, round(elapsed, 2), len(queries))

        def update():
            with transaction.atomic():
                q = inventory[2]
                a = Attempt.objects.create(
                    user=u, question=q, workspace="Reviewed", family=q.family, answer=1
                )
                grade(a)

        def summary():
            tree = Tree(v)
            return tree.coverage(profiles(tree, u, "Reviewed"))

        measure("states", lambda: states(u, "Reviewed"))
        measure("plan", lambda: plan(u, "Reviewed"))
        measure("map", summary)
        measure("write", update)


if __name__ == "__main__":
    run()
