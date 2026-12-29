"""Student-facing Historical PYQ Practice & Eligibility Explorer (/pyq/).

Accessible strictly to active staff OR authorized Private Preview users.
Never serves rights-unverified PDFs or unkeyed OCR records as playable questions.
Clearly reports playable count (0 until official keys & rights are verified).
"""

from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.http import require_GET

from study.preview import can_use_preview
from study.workspace_resolver import resolve_workspace

from .pyq_engine import (
    bounded_planner_historical_weight,
    next_progression_stage,
    select_pyq_practice,
)


@require_GET
def pyq_home(request):
    if not request.user.is_active or (
        not request.user.is_staff and not can_use_preview(request.user)
    ):
        raise PermissionDenied

    workspace = resolve_workspace(request)
    concept_id = (request.GET.get("concept") or "").strip() or None
    subject = (request.GET.get("subject") or "").strip() or None
    raw_year = (request.GET.get("year") or "").strip()
    year = int(raw_year) if raw_year.isdigit() else None
    mode = (request.GET.get("mode") or "unattempted").strip()
    if mode not in ("unattempted", "incorrect", "mixed"):
        mode = "unattempted"

    result = select_pyq_practice(
        request.user,
        workspace,
        concept_id=concept_id,
        subject=subject,
        year=year,
        mode=mode,
        limit=20,
    )
    progression = (
        next_progression_stage(request.user, concept_id, workspace)
        if concept_id
        else None
    )
    weight = bounded_planner_historical_weight(concept_id) if concept_id else None
    return render(
        request,
        "pyq/index.html",
        {
            "page": "PYQ Explorer",
            "workspace": workspace,
            "result": result,
            "playable_count": result["count"],
            "complete_verified_papers": 0,
            "progression": progression,
            "weight": weight,
            "filters": {
                "concept": concept_id or "",
                "subject": subject or "",
                "year": raw_year,
                "mode": mode,
            },
        },
    )
