"""Batch ingest validated local Original lesson JSON pack as Pending Document rows.

Strictly refuses unauthorized sources (OpenStax/NCERT/NTA/Demo).
Requires an active staff uploader user with intelligence.add_document permission.
Never auto-approves documents — every ingested document stays state='pending'.
"""

import json
import pathlib

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from intelligence.academic_schema import verify_pack
from intelligence.documents import digest, split
from intelligence.models import Chunk, Document
from study.models import AcademicSource, Concept

BLOCKED_PREFIXES = ("openstax", "ncert", "nta-", "nmc-", "orbit-demo")


class Command(BaseCommand):
    help = "Validate and ingest a canonical v1.0 lesson JSON pack into Document/Chunk as Pending (requires staff uploader)."

    def add_arguments(self, parser):
        parser.add_argument("pack_file", type=pathlib.Path)
        parser.add_argument(
            "--uploader",
            required=True,
            help="Existing staff username with add_document perm.",
        )
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, pack_file, uploader, dry_run, **kwargs):
        user = User.objects.filter(
            username=uploader, is_active=True, is_staff=True
        ).first()
        if not user or not user.has_perm("intelligence.add_document"):
            raise CommandError(
                "Valid active staff user with intelligence.add_document is required."
            )
        try:
            pack = json.loads(pack_file.read_text(encoding="utf-8"))
            records = verify_pack(pack)
        except Exception as exc:
            raise CommandError(f"Pack validation failed: {exc}") from exc
        if pack.get("record_type") != "lesson":
            raise CommandError("Expected record_type='lesson'.")

        ingested = skipped = 0
        for rec in records:
            scode = rec["source_code"]
            if scode.startswith(BLOCKED_PREFIXES):
                raise CommandError(f"Refusing blocked/non-original source '{scode}'.")
            src = AcademicSource.objects.filter(code=scode).first()
            if (
                not src
                or src.category not in ("Original", "AI candidate")
                or not src.can_store
            ):
                raise CommandError(
                    f"Source '{scode}' missing or not permitted for local storage."
                )
            concept = Concept.objects.filter(pk=rec["concept_id"]).first()
            if not concept:
                raise CommandError(f"Concept '{rec['concept_id']}' not found.")

            data = rec["body_markdown"].encode("utf-8")
            sha = digest(data)
            existing = Document.objects.filter(
                source=src, code=rec["code"], digest=sha, current=True
            ).first()
            if existing:
                skipped += 1
                continue
            if dry_run:
                ingested += 1
                continue

            parts = list(split([rec["body_markdown"]], ".md", 600, 60))
            ver = (
                Document.objects.filter(source=src, code=rec["code"])
                .order_by("-version")
                .values_list("version", flat=True)
                .first()
                or 0
            ) + 1
            Document.objects.filter(source=src, code=rec["code"], current=True).update(
                current=False
            )
            doc = Document.objects.create(
                workspace="Reviewed",
                source=src,
                code=rec["code"],
                version=ver,
                title=rec["title"][:180],
                concept=concept,
                subject=rec["subject"],
                topic=(rec.get("topic") or concept.chapter)[:120],
                resource=None,
                provenance={
                    "source": src.pk,
                    "category": src.category,
                    "syllabus_version": rec.get("syllabus_version") or "nmc-2026-map2",
                    "concept_origin_version": concept.version,
                    "reused_from_demo": concept.version == "demo-v1",
                    "origin_status": "pending_independent_review",
                    "schema_pack": pack.get("pack_id"),
                },
                digest=sha,
                policy="paragraph-1/.md/600/60",
                state="pending",
                current=True,
                error="",
                uploader=user,
            )
            Chunk.objects.bulk_create([Chunk(document=doc, **p) for p in parts])
            ingested += 1

        mode = "DRY-RUN" if dry_run else "INGESTED"
        self.stdout.write(
            f"{mode}: {ingested} pending lesson docs, {skipped} already current."
        )
