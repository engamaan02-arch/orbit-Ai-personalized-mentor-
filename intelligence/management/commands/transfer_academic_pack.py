"""Management command: export or idempotently import an academic-only, zero-PII Orbit pack."""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from intelligence.academic_transfer import export_academic_pack, import_academic_pack


class Command(BaseCommand):
    help = "Export (zero-PII) or idempotently import a checksummed Orbit academic transfer pack."

    def add_arguments(self, parser):
        sub = parser.add_subparsers(dest="action", required=True)
        ex = sub.add_parser("export", help="Export academic-only pack to JSON.")
        ex.add_argument("output_path", type=Path)
        ex.add_argument("--include-legacy-embeddings", action="store_true")
        im = sub.add_parser("import", help="Import academic-only pack (idempotent).")
        im.add_argument("input_path", type=Path)
        im.add_argument(
            "--allow-target",
            action="store_true",
            help="Explicitly authorize writing academic records to the active DB target.",
        )

    def handle(self, *args, **options):
        try:
            if options["action"] == "export":
                rep = export_academic_pack(
                    options["output_path"],
                    include_legacy_embeddings=bool(
                        options["include_legacy_embeddings"]
                    ),
                )
            else:
                rep = import_academic_pack(
                    options["input_path"],
                    allow_target=bool(options["allow_target"]),
                )
        except (FileNotFoundError, PermissionError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(rep, indent=2, ensure_ascii=False))
