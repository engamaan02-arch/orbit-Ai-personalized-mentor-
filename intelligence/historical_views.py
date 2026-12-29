"""Authorized Historical NEET Intelligence Explorer (/historical/).

Accessible ONLY to active staff OR explicitly authorized Private Preview accounts.
Reads aggregate factual statistics from owner-supplied PDF extraction checkpoints
(.audit/historical-papers/analysis/historical_summary.json).
Never serves raw PDFs or full extracted copyrighted text publicly.
Never labels coaching keys as official NTA final keys.
"""

from __future__ import annotations

import csv
import json
import pathlib

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.http import require_GET

from study.models import Question, SyllabusNode
from study.preview import can_use_preview

from .data_paths import resolve_data_file

MATRIX_PATH = settings.BASE_DIR / "docs" / "NEET_HISTORICAL_ACQUISITION_MATRIX.csv"
SUMMARY_PATH = resolve_data_file(
    "historical_summary.json",
    ".audit/historical-papers/analysis/historical_summary.json",
)
META_PACK_PATH = resolve_data_file(
    "historical-exams-verified-metadata.json",
    ".audit/content-staging/json-packs/historical-exams-verified-metadata.json",
)


def _load_summary() -> dict | None:
    if not SUMMARY_PATH.is_file():
        return None
    try:
        return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


@require_GET
def historical_dashboard(request):
    if not request.user.is_active or (
        not request.user.is_staff and not can_use_preview(request.user)
    ):
        raise PermissionDenied

    summary = _load_summary()
    sessions_matrix = []
    if MATRIX_PATH.exists():
        with MATRIX_PATH.open(encoding="utf-8") as f:
            sessions_matrix = list(csv.DictReader(f))

    year_filter = request.GET.get("year", "").strip()
    status_filter = request.GET.get("status", "").strip()
    filtered_matrix = sessions_matrix
    if year_filter.isdigit():
        filtered_matrix = [s for s in filtered_matrix if s.get("year") == year_filter]
    if status_filter:
        filtered_matrix = [
            s
            for s in filtered_matrix
            if status_filter.lower()
            in (s.get("lifecycle_status", "") + " " + s.get("session", "")).lower()
        ]

    supplied_sessions = summary.get("sessions", []) if summary else []
    if year_filter.isdigit():
        supplied_sessions = [
            s for s in supplied_sessions if str(s.get("year")) == year_filter
        ]

    years = sorted(
        {s["year"] for s in sessions_matrix if s.get("year", "").isdigit()}
        | {str(s["year"]) for s in (summary.get("sessions", []) if summary else [])},
        reverse=True,
    )

    orig_pending = (
        Question.objects.filter(state="Pending", demo=False)
        .exclude(code__startswith="p5e-gap-")
        .count()
    )
    orig_approved = Question.objects.filter(state="Approved").count()
    syllabus_objectives = SyllabusNode.objects.filter(
        version_id="nmc-2026-map2", kind="Concept"
    ).count()

    pack_note = ""
    if pathlib.Path(META_PACK_PATH).exists():
        pack_note = (
            json.loads(META_PACK_PATH.read_text(encoding="utf-8"))
            .get("meta", {})
            .get("note", "")
        )

    format_rows = []
    if summary:
        f_dist = summary.get("format_distribution", {})
        f_pct = summary.get("format_pct", {})
        for k, cnt in f_dist.items():
            format_rows.append(
                {
                    "label": k.replace("_", " ").title(),
                    "count": cnt,
                    "pct": f_pct.get(k, 0),
                }
            )

    return render(
        request,
        "historical/dashboard.html",
        {
            "page": "Historical NEET",
            "summary": summary,
            "supplied_sessions": supplied_sessions,
            "format_rows": format_rows,
            "sessions": filtered_matrix,
            "all_count": len(sessions_matrix),
            "years": years,
            "year_filter": year_filter,
            "status_filter": status_filter,
            "orig_pending": orig_pending,
            "orig_approved": orig_approved,
            "syllabus_objectives": syllabus_objectives,
            "pack_note": pack_note,
        },
    )
