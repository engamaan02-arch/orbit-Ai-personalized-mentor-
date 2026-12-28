"""Management command: fail-closed dry-run validator/importer for authorized 2016–2026 PYQs."""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from intelligence.pyq_bulk_importer import load_pyq_records, process_pyq_batch


class Command(BaseCommand):
    help = (
        "Validate (dry-run by default) or import rights-verified 2016–2026 NEET UG PYQs "
        "as Pending records requiring independent academic review."
    )

    def add_arguments(self, parser):
        parser.add_argument("input_file", help="Path to JSON or CSV PYQ file.")
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Write valid Pending rows into DB (refused unless rights are verified).",
        )
        parser.add_argument(
            "--i-have-verified-rights",
            action="store_true",
            help="Explicit confirmation that written rights permission exists for every record.",
        )
        parser.add_argument(
            "--operator",
            default="owner-cli",
            help="Operator label stored in ImportBatch metadata.",
        )

    def handle(self, *args, **options):
        path = Path(options["input_file"])
        try:
            records = load_pyq_records(path)
            report = process_pyq_batch(
                records,
                apply=bool(options["apply"]),
                rights_confirmed=bool(options["i_have_verified_rights"]),
                operator=str(options["operator"]),
            )
        except (FileNotFoundError, ValueError, PermissionError) as exc:
            raise CommandError(str(exc)) from exc

        self.stdout.write(json.dumps(report, indent=2, ensure_ascii=False))
