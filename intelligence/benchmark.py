"""Synthetic local microbenchmark. Run as an explicit test label only."""

from statistics import median
from time import perf_counter

from django.core.cache import cache
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from study.test_diagnostics import DiagnosticFixture

from .rag import answer
from .retrieval import index_document, retrieve
from .tests import sample


@override_settings(
    ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
)
class SmallCorpus(DiagnosticFixture, TestCase):
    def test_pipeline(self):
        data = "\n\n".join(
            f"Voltage and current for synthetic conductor {i}." for i in range(64)
        ).encode()

        def measure(label, fn, repeats=1, cold=False):
            samples = []
            for _ in range(repeats):
                if cold:
                    cache.clear()
                with CaptureQueriesContext(connection) as queries:
                    start = perf_counter()
                    result = fn()
                    samples.append(((perf_counter() - start) * 1000, len(queries)))
            print(
                label,
                "median ms",
                round(median(s[0] for s in samples), 2),
                "SQL",
                median(s[1] for s in samples),
            )
            return result

        d = measure("ingest", lambda: sample(self.staff, data))
        self.assertEqual(measure("index", lambda: index_document(self.staff, d)), 64)
        self.assertEqual(
            len(
                measure(
                    "keyword",
                    lambda: retrieve(self.u, "Demo", "voltage", method="keyword"),
                    5,
                )
            ),
            3,
        )
        for cold in (True, False):
            result = measure(
                "cold" if cold else "warm",
                lambda: answer(self.u, "Demo", "voltage"),
                5,
                cold,
            )
            self.assertEqual(result["status"], "ok")
