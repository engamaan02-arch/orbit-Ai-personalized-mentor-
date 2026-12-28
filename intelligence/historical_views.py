"""Staff-only Historical NEET Intelligence dashboard (/historical/).

Clearly distinguishes verified metadata-only sessions from complete-paper records.
Never fabricates charts or statistics for unacquired papers/keys.
"""

import csv
import json
import pathlib

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.http import require_GET

from study.models import Question, SyllabusNode

MATRIX_PATH = settings.BASE_DIR / "docs" / "NEET_HISTORICAL_ACQUISITION_MATRIX.csv"
META_PACK_PATH = (
    settings.BASE_DIR
    / ".audit"
    / "content-staging"
    / "json-packs"
    / "historical-exams-verified-metadata.json"
)


@require_GET
def historical_dashboard(request):
    if not request.user.is_active or not request.user.is_staff:
        raise PermissionDenied

    sessions = []
    if MATRIX_PATH.exists():
        with MATRIX_PATH.open(encoding="utf-8") as f:
            sessions = list(csv.DictReader(f))

    year_filter = request.GET.get("year", "").strip()
    status_filter = request.GET.get("status", "").strip()
    filtered = sessions
    if year_filter.isdigit():
        filtered = [s for s in filtered if s.get("year") == year_filter]
    if status_filter:
        filtered = [
            s
            for s in filtered
            if status_filter.lower()
            in (s.get("lifecycle_status", "") + " " + s.get("session", "")).lower()
        ]

    years = sorted(
        {s["year"] for s in sessions if s.get("year", "").isdigit()}, reverse=True
    )
    total_papers = sum(int(s.get("papers_acquired") or 0) for s in sessions)
    total_keys = sum(int(s.get("answer_keys_acquired") or 0) for s in sessions)
    total_parsed = sum(int(s.get("parsed_question_count") or 0) for s in sessions)
    meta_loaded = pathlib.Path(META_PACK_PATH).exists()
    pack_note = ""
    if meta_loaded:
        pack_note = (
            json.loads(META_PACK_PATH.read_text(encoding="utf-8"))
            .get("meta", {})
            .get("note", "")
        )

    # Original practice inventory shown separately (NEVER mixed with PYQs!)
    orig_pending = (
        Question.objects.filter(state="Pending")
        .exclude(code__startswith="p5e-gap-")
        .count()
    )
    orig_approved = Question.objects.filter(state="Approved").count()
    syllabus_objectives = SyllabusNode.objects.filter(
        version_id="nmc-2026-map2", kind="Concept"
    ).count()

    return render(
        request,
        "historical/dashboard.html",
        {
            "sessions": filtered,
            "all_count": len(sessions),
            "years": years,
            "year_filter": year_filter,
            "status_filter": status_filter,
            "total_papers": total_papers,
            "total_keys": total_keys,
            "total_parsed": total_parsed,
            "orig_pending": orig_pending,
            "orig_approved": orig_approved,
            "syllabus_objectives": syllabus_objectives,
            "pack_note": pack_note,
        },
    )
