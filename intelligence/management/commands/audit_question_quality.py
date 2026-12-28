"""Read-only NEET Question Quality Intelligence audit command."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from intelligence.quality_intelligence import audit_sqlite_readonly


class Command(BaseCommand):
    help = "Run a read-only multidimensional quality audit of the Orbit question bank."

    def add_arguments(self, parser):
        parser.add_argument(
            "--out",
            default=".audit/journey/question_quality_report.json",
            help="Output JSON report path.",
        )

    def handle(self, *args, **opts):
        import json

        db_path = Path(settings.BASE_DIR) / "db.sqlite3"
        report = audit_sqlite_readonly(db_path)
        out_path = Path(settings.BASE_DIR) / opts["out"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        self.stdout.write(
            f"AUDIT_OK: substantive_pending={report['substantive_pending']}, "
            f"families={report['distinct_families']}, "
            f"approved={report['approved']}, "
            f"tiers={report['provisional_difficulty_tiers']}, "
            f"flagged={report['flagged_questions']}, "
            f"out={out_path}"
        )
