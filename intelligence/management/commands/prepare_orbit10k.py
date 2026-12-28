"""Offline preparation; catalog access is explicitly read-only."""

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from intelligence.orbit10k import prepare


class Command(BaseCommand):
    help = "Verify, map and screen the private 10K archive; export reports without DB writes."

    def add_arguments(self, parser):
        parser.add_argument("--stage", type=Path, required=True)
        parser.add_argument("--catalog", type=Path, required=True)
        parser.add_argument("--output", type=Path, required=True)

    def handle(self, stage, catalog, output, **kwargs):
        private = (settings.BASE_DIR / ".audit").resolve()
        if not output.resolve().is_relative_to(
            private
        ) or not stage.resolve().is_relative_to(private):
            raise CommandError("Use private ignored .audit paths")
        try:
            result = prepare(stage, catalog, output)
        except (ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(result, ensure_ascii=False))
