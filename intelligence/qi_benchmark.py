"""Synthetic in-memory benchmark for Phase 5C Question Intelligence."""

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

    from intelligence import qi_family, qi_screening, qi_service
    from intelligence.documents import ingest
    from intelligence.models import QuestionCandidate
    from intelligence.retrieval import index_document, retrieve
    from study.models import AcademicSource, Concept

    staff = User.objects.create_superuser("qi-bench-staff")
    concept = Concept.objects.filter(version="demo-v1", subject="Physics").first()
    src = AcademicSource.objects.get(pk="orbit-demo")
    doc = ingest(
        staff,
        src,
        concept,
        code="qi-bench-ohm",
        title="Bench Ohm",
        filename="ohm.md",
        data=b"# Ohm\n\nVoltage V equals current I times resistance R in SI units.",
    )
    index_document(staff, doc)
    qi_service.generate_candidates(
        staff,
        "Demo",
        concept,
        learning_objective="Ohm bench",
        strategy="numerical",
        count=5,
        source=src,
    )
    sample_cand = {
        "subject": "Physics",
        "stem": "A 3 ohm resistor across 6 V carries what steady current?",
        "options": ["2 A", "18 A", "0.5 A", "3 A"],
        "key": 0,
        "explanation": "I = V/R = 6/3 = 2 A.",
        "source_citations": [{"id": "1"}],
        "provenance": {"meta": {"formula": "ohm", "V": 6, "R": 3, "unit": "A"}},
    }

    def measure(label, fn):
        fn()
        times, counts = [], []
        for _ in range(5):
            with CaptureQueriesContext(connection) as q:
                t0 = perf_counter()
                fn()
                times.append((perf_counter() - t0) * 1000)
                counts.append(len(q))
        print(f"{label:28s} {median(times):7.2f} ms | {counts[-1]:2d} SQL")

    print("Phase 5C Question Intelligence benchmark (in-memory SQLite):")
    measure(
        "candidate_validation",
        lambda: qi_screening.screen_candidate(sample_cand),
    )
    measure(
        "duplicate_family_screen",
        lambda: qi_family.screen_duplicates_and_family(
            sample_cand["stem"],
            sample_cand["options"],
            "bench-fam",
            concept_id=concept.pk,
        ),
    )
    measure(
        "rag_retrieve",
        lambda: retrieve(
            staff, "Demo", "Ohm law voltage resistance", limit=3, method="hybrid"
        ),
    )
    measure(
        "review_queue_read",
        lambda: list(
            QuestionCandidate.objects.filter(workspace="Demo")
            .select_related("concept", "request", "reviewer")
            .order_by("-created", "-pk")[:50]
        ),
    )
    measure(
        "batch_generate_screen_5",
        lambda: qi_service.generate_candidates(
            staff,
            "Demo",
            concept,
            learning_objective="Ohm bench batch",
            strategy="numerical",
            count=5,
            source=src,
        ),
    )


if __name__ == "__main__":
    main()
