"""Import only on the positively identified disposable test database."""

import json
import resource
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from intelligence.orbit10k import SOURCE, ensure_rehearsal_target, import_pack
from study.models import AcademicSource


class Command(BaseCommand):
    help = (
        "Rehearse a pending-only 10K pack and identical replay, isolated targets only."
    )

    def add_arguments(self, parser):
        parser.add_argument("--pack", type=Path, required=True)

    def handle(self, pack, **kwargs):
        try:
            ensure_rehearsal_target()
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        if not pack.resolve().is_relative_to((settings.BASE_DIR / ".audit").resolve()):
            raise CommandError("Use private staged pack")
        data = json.loads(pack.read_text())
        AcademicSource.objects.get_or_create(
            code=SOURCE,
            defaults=dict(
                category="AI candidate",
                name="Orbit 10K generated review candidates",
                provider="Orbit",
                reference="Owner-supplied draft archive, rehearsal only",
                syllabus="nmc-2026-map2",
                can_import=True,
                can_store=True,
                verified=False,
            ),
        )
        queries = 0

        def count(execute, sql, params, many, context):
            nonlocal queries
            queries += 1
            return execute(sql, params, many, context)

        with connection.execute_wrapper(count):
            first = import_pack(data)
        first["sql_queries"] = queries
        queries = 0
        with connection.execute_wrapper(count):
            again = import_pack(data)
        again["sql_queries"] = queries
        if first["rows"] != data["count"] or again["rows"] != first["rows"]:
            raise CommandError("Import count or repeat mismatch")
        connection.check_constraints()
        self.stdout.write(
            json.dumps(
                dict(
                    first=first,
                    repeat=again,
                    peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                )
            )
        )
