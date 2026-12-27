"""Run with python -m study.benchmark. All records live only in memory."""

import os
from time import perf_counter


def main():
    import django

    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    from django.conf import settings

    from config.disposable import use_memory

    use_memory()
    settings.ALLOWED_HOSTS = ["testserver"]
    django.setup()
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    from django.test import Client
    from django.test.utils import CaptureQueriesContext
    from django.utils.timezone import localdate, now

    from .engine import queue
    from .imports import commit, preview
    from .models import AcademicSource, Concept, Profile, Question
    from .test_content import BANK, payload, sample

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    Concept.objects.create(code="motion", name="Fixture", version="fixture")
    AcademicSource.objects.create(
        code="fixture",
        name="Synthetic",
        category="Original",
        syllabus="fixture",
        verified=True,
        checked=localdate(),
        can_import=True,
        can_store=True,
        can_redistribute=True,
    )
    admin = User.objects.create_superuser("benchmark")
    student = User.objects.create_user("student")
    Profile.objects.create(user=student, name="Synthetic")
    c = Client()
    c.force_login(admin)
    c.get(BANK)
    previous = 0
    for size in (100, 1000, 10000):
        start = perf_counter()
        for offset in range(previous, size, 1000):
            raw = payload(
                *(
                    sample(
                        code=f"q{i}",
                        family=f"family{i}",
                        stem=f"Fixture number {i} for search",
                    )
                    for i in range(offset, min(offset + 1000, size))
                )
            )
            commit("batch.json", raw, "benchmark")
        duration = perf_counter() - start
        # Only for selection timing. Never use this shortcut on persistent data.
        Question.objects.filter(state="Pending").update(
            state="Approved", reviewed_at=now(), reviewer="synthetic"
        )
        assert Question.objects.count() == size

        def measure(fn):
            t = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                result = fn()
            if hasattr(result, "status_code"):
                assert result.status_code == 200
            return f"{(perf_counter() - t) * 1000:.1f}ms/{len(queries)}q"

        print(
            size,
            "added",
            size - previous,
            round(duration, 3),
            "s",
            "search",
            measure(lambda: c.get(BANK, {"q": "Fixture", "p": 2})),
            "coverage",
            measure(lambda: c.get(BANK + "coverage/")),
            "queue",
            measure(lambda: queue(student, "Reviewed")),
            "duplicate100",
            measure(
                lambda: preview(
                    "file.json",
                    payload(
                        *(
                            sample(
                                code=f"q{i}",
                                family=f"family{i}",
                                stem=f"Fixture number {i} for search",
                            )
                            for i in range(100)
                        )
                    ),
                )
            ),
            "page2",
            c.get(BANK, {"p": 2}).content.count(b'class="action-select"'),
            flush=True,
        )
        previous = size


if __name__ == "__main__":
    main()
