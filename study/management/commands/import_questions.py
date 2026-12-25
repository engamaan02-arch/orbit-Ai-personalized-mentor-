import csv
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from study.imports import LIMIT, commit, preview, signature
from study.models import ImportBatch


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--confirm", action="store_true")

    def handle(self, file, dry_run, confirm, **kwargs):
        try:
            with file.open("rb") as f:
                raw = f.read(LIMIT + 1)
            if previous := ImportBatch.objects.filter(
                digest=signature(file.name, raw)
            ).first():
                self.stdout.write(f"Already imported {previous.token}")
                return
            rows, report = preview(file.name, raw)
            for item in report:
                if item["level"] != "Info":
                    self.stdout.write(str(item))
            self.stdout.write(f"{len(rows)} candidates")
            if any(item["level"] == "Error" for item in report):
                raise CommandError("Fix errors first.")
            if dry_run:
                return
            if (
                not confirm
                and input("Import pending candidates? Type IMPORT: ") != "IMPORT"
            ):
                raise CommandError("Cancelled.")
            self.stdout.write(str(commit(file.name, raw, "local CLI").token))
        except (OSError, ValueError, csv.Error, ValidationError, EOFError) as e:
            raise CommandError(str(e)) from e
