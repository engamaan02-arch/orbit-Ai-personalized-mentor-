"""Explicit full staged-pack rehearsal on the disposable test database."""

import json
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase

from study.content import inventory
from study.models import Concept, Question
from study.postgres_checks import local_only


class FullPack(TransactionTestCase):
    def test_private_pack_rehearsal(self):
        if connection.vendor == "postgresql":
            local_only()
        self.assertEqual(settings.ORBIT_ENV, "test")
        root = Path(settings.BASE_DIR) / ".audit/phase5e1/reports"
        catalog = json.loads((root / "catalog.json").read_text())
        call_command("seed_demo")
        existing = set(Concept.objects.values_list("pk", flat=True))
        Concept.objects.bulk_create(
            [
                Concept(**n["concept_record"])
                for n in catalog
                if n["concept"] not in existing
            ]
        )
        before = list(Question.objects.filter(state="Demo").order_by("pk").values())
        if connection.vendor == "postgresql":
            with connection.cursor() as cur:
                cur.execute("select pg_database_size(current_database())")
                size_before = cur.fetchone()[0]
        call_command("rehearse_orbit10k", pack=root / "question_pack.json")
        self.assertEqual(
            before, list(Question.objects.filter(state="Demo").order_by("pk").values())
        )
        self.assertFalse(inventory("Reviewed").exists())
        self.assertEqual(
            Question.objects.filter(
                reference_id="orbit-10k-drafts", state="Pending", purpose="Guided"
            ).count(),
            json.loads((root / "summary.json").read_text())["importable"],
        )
        if connection.vendor == "postgresql":
            with connection.cursor() as cur:
                cur.execute("select pg_database_size(current_database())")
                print(
                    "PG size before/after", size_before, cur.fetchone()[0], flush=True
                )
