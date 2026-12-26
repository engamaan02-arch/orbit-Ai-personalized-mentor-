from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from study.syllabus import LIMIT, load, parse


class Command(BaseCommand):
    help = "Validate or import one syllabus snapshot as a draft."

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, file, dry_run, **kwargs):
        try:
            with file.open("rb") as f:
                version, counts, status = load(
                    parse(file.name, f.read(LIMIT + 1)), "Local CLI", dry_run
                )
            self.stdout.write(f"{status} · {version.code} · {counts}")
        except (OSError, ValidationError) as e:
            raise CommandError(str(e)) from e
