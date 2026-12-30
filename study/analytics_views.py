"""Phase 53 — Comprehensive Student Analytics (/analytics/) & Question Report Endpoint."""

from __future__ import annotations

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from . import orchestrator, reporting
from .models import Attempt, Question
from .workspace_resolver import resolve_workspace


@require_GET
def analytics_home(request):
    workspace = resolve_workspace(request)
    decision = orchestrator.decide_next_activity(request.user, workspace)
    data = orchestrator.subject_branch_analytics(request.user, workspace)
    return render(
        request,
        "analytics.html",
        {
            "page": "Full Analytics",
            "workspace": workspace,
            "decision": decision,
            "branches": data["branches"],
            "mock_trend": data["mock_trend"],
            "total_independent": data["total_independent_attempts"],
        },
    )


@require_POST
def report_question(request):
    code = (request.POST.get("question_code") or "").strip()
    qid = (request.POST.get("question_id") or "").strip()
    reason = (request.POST.get("reason") or "").strip()
    note = (request.POST.get("note") or "").strip()
    att_id = (request.POST.get("attempt_id") or "").strip()

    if qid.isdigit():
        q = get_object_or_404(Question, pk=int(qid))
    elif code:
        q = get_object_or_404(Question, code=code)
    else:
        return JsonResponse({"status": "error", "reason": "missing_question"}, status=400)

    att = (
        Attempt.objects.filter(user=request.user, pk=int(att_id)).first()
        if att_id.isdigit()
        else None
    )
    try:
        res = reporting.record_question_report(
            request.user, q, reason=reason, note=note, attempt=att
        )
    except ValueError as exc:
        return JsonResponse({"status": "error", "reason": str(exc)}, status=400)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse(res)
    if res.get("persisted"):
        messages.success(
            request,
            f"Question issue recorded ({res['reason_label']}). Canonical answer key was not auto-changed.",
        )
    else:
        messages.warning(request, res.get("detail") or "Could not persist report without an attempt.")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "/"
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = "/"
    return redirect(next_url)
