"""Synthetic in-memory benchmark for Phase 5B Mentor services."""

import os
from statistics import median
from time import perf_counter

import django


def main():
    from config.disposable import use_memory

    use_memory()
    os.environ["ORBIT_AI_MODE"] = "offline"
    os.environ["ORBIT_AI_STOP"] = "0"
    django.setup()
    from django.conf import settings
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    settings.ORBIT_AI_MODE = "offline"
    settings.ORBIT_AI_STOP = False
    settings.ORBIT_AI_VECTOR = "portable"
    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_demo")

    from intelligence import mentor, mentor_context, mentor_memory
    from intelligence.documents import ingest
    from intelligence.retrieval import index_document, retrieve
    from study.models import AcademicSource, Concept, Profile

    staff = User.objects.create_superuser("bench-staff")
    student = User.objects.create_user("bench-student")
    Profile.objects.create(user=student, name="Bench")
    concept = Concept.objects.filter(version="demo-v1").order_by("pk").first()
    doc = ingest(
        staff,
        AcademicSource.objects.get(pk="orbit-demo"),
        concept,
        code="bench-ohm",
        title="Bench Circuits",
        filename="bench.md",
        data=b"# Circuits\n\n"
        + b"\n\n".join(
            f"Voltage relation passage {i}: V equals I times R in SI units.".encode()
            for i in range(1, 25)
        ),
    )
    index_document(staff, doc)
    first = mentor.ask(
        student,
        "Demo",
        "voltage relation",
        mode="learn_basics",
        concept_code=concept.pk,
    )
    sid = first["session_id"]
    session = mentor_memory.get_session(student, "Demo", sid)
    for i in range(4):
        mentor.ask(
            student,
            "Demo",
            f"voltage follow up {i}",
            mode="doubt",
            session_id=sid,
            concept_code=concept.pk,
        )

    def measure(label, fn):
        fn()  # warmup
        times, counts = [], []
        for _ in range(5):
            with CaptureQueriesContext(connection) as q:
                t0 = perf_counter()
                fn()
                times.append((perf_counter() - t0) * 1000)
                counts.append(len(q))
        print(f"{label:28s} {median(times):7.2f} ms | {counts[-1]:2d} SQL")

    print("Phase 5B Mentor benchmark (in-memory SQLite, synthetic Demo):")
    measure(
        "context_build",
        lambda: mentor_context.build_context(
            student, "Demo", concept_code=concept.pk, mode_key="doubt", session=session
        ),
    )
    measure(
        "memory_snapshot",
        lambda: mentor_memory.memory_snapshot(student, "Demo", session=session),
    )
    measure("session_list", lambda: mentor_memory.list_sessions(student, "Demo"))
    measure(
        "rag_retrieve",
        lambda: retrieve(student, "Demo", "voltage relation", limit=3, method="hybrid"),
    )
    measure(
        "mentor_ask_no_persist",
        lambda: mentor.ask(
            student,
            "Demo",
            "voltage relation",
            mode="doubt",
            session_id=sid,
            concept_code=concept.pk,
            persist=False,
        ),
    )
    measure(
        "mentor_ask_persist",
        lambda: mentor.ask(
            student,
            "Demo",
            "voltage relation",
            mode="doubt",
            session_id=sid,
            concept_code=concept.pk,
            persist=True,
        ),
    )


if __name__ == "__main__":
    main()
