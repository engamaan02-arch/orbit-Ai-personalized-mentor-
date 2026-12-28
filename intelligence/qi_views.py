"""Staff-only Question Intelligence workspace (/qi/)."""

import json
import uuid

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from study.models import AcademicSource, Concept

from . import qi_service
from .models import GenerationRequest, QuestionCandidate
from .providers import Failure, enabled
from .qi_strategies import MAX_BATCH_SIZE, STRATEGIES


def _check_staff_view(user):
    if not user.is_active or not user.is_staff:
        raise PermissionDenied


def staged_inventory_summary(user):
    """Only local authorized staff may view aggregate private staging results."""
    if settings.ORBIT_ENV != "local" or not user.has_perm("study.view_question"):
        return None
    path = settings.BASE_DIR / ".audit/phase5e3/reports/cumulative_summary.json"
    if not path.is_file():
        path = settings.BASE_DIR / ".audit/phase5e2/reports/summary.json"
    if not path.is_file():
        path = settings.BASE_DIR / ".audit/phase5e1/reports/summary.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        fields = {
            "total": data["records"],
            "structural": data["structural_valid"],
            "eligible": data["importable"],
            "quarantined": data["status"].get("Quarantined", 0),
            "correction": data["status"].get("Requires correction", 0),
            "rejected": data["status"].get("Rejected", 0),
            "families": data["source_families"],
            "mapping_high": data["mapping"].get("High-confidence candidate", 0),
            "numerical_verified": data["numerical"].get("independently_verified", 0),
        }
        return (
            fields if all(type(v) is int and v >= 0 for v in fields.values()) else None
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


@never_cache
@require_http_methods(["GET", "POST"])
def qi_dashboard(request):
    _check_staff_view(request.user)
    workspace = request.session.get("workspace", "Demo")
    if workspace not in ("Demo", "Reviewed"):
        workspace = "Demo"
    ai_active = enabled()
    db_error = False
    candidates = []
    requests_list = []
    concepts = list(Concept.objects.order_by("subject", "name")[:200])
    sources = list(AcademicSource.objects.order_by("code")[:100])
    coverage = {}

    try:
        if request.method == "POST":
            concept = get_object_or_404(Concept, pk=request.POST.get("concept"))
            source_id = request.POST.get("source") or None
            source = (
                AcademicSource.objects.filter(pk=source_id).first()
                if source_id
                else None
            )
            count = int(request.POST.get("count", "1"))
            req = qi_service.generate_candidates(
                request.user,
                request.POST.get("workspace", workspace),
                concept,
                learning_objective=request.POST.get("learning_objective", ""),
                strategy=request.POST.get("strategy", "foundational"),
                purpose=request.POST.get("purpose") or None,
                count=count,
                source=source,
                request_id=request.POST.get("request_id") or uuid.uuid4().hex,
            )
            if req.state == "Generated":
                messages.success(
                    request,
                    f"Request #{req.pk} generated {req.candidates.count()} candidate draft(s) (unapproved).",
                )
            else:
                messages.warning(
                    request,
                    f"Request #{req.pk} state: {req.state} ({req.error_code or 'check evidence/rights'}).",
                )
            return redirect("qi_dashboard")

        candidates = list(
            QuestionCandidate.objects.filter(workspace=workspace)
            .select_related("concept", "request", "reviewer")
            .order_by("-created", "-pk")[:50]
        )
        requests_list = list(
            GenerationRequest.objects.filter(workspace=workspace)
            .select_related("concept", "owner")
            .order_by("-created", "-pk")[:20]
        )
        coverage = {
            "total": QuestionCandidate.objects.filter(workspace=workspace).count(),
            "passed": QuestionCandidate.objects.filter(
                workspace=workspace, screening_status="Passed"
            ).count(),
            "warnings": QuestionCandidate.objects.filter(
                workspace=workspace, screening_status="Warnings"
            ).count(),
            "failed": QuestionCandidate.objects.filter(
                workspace=workspace, screening_status="Failed"
            ).count(),
            "eligible": QuestionCandidate.objects.filter(
                workspace=workspace, review_status="Eligible for import"
            ).count(),
            "imported": QuestionCandidate.objects.filter(
                workspace=workspace, review_status="Imported pending"
            ).count(),
        }
    except DatabaseError:
        db_error = True
    except (Failure, ValueError) as exc:
        code = exc.code if isinstance(exc, Failure) else "invalid"
        messages.error(request, f"Generation rejected ({code}).")

    return render(
        request,
        "qi/dashboard.html",
        {
            "page": "Question Intelligence",
            "workspace": workspace,
            "active": ai_active and not db_error,
            "db_error": db_error,
            "concepts": concepts,
            "sources": sources,
            "strategies": STRATEGIES,
            "max_batch": MAX_BATCH_SIZE,
            "candidates": candidates,
            "requests_list": requests_list,
            "coverage": coverage,
            "staged_inventory": staged_inventory_summary(request.user),
            "request_token": uuid.uuid4().hex,
        },
    )


@never_cache
@require_http_methods(["GET"])
def qi_detail(request, candidate_id):
    _check_staff_view(request.user)
    cand = get_object_or_404(
        QuestionCandidate.objects.select_related(
            "concept",
            "request__owner",
            "request__source_scope",
            "reviewer",
            "imported_question",
        ),
        pk=candidate_id,
    )
    events = list(cand.events.select_related("actor").order_by("-created", "-pk"))
    revisions = list(
        QuestionCandidate.objects.filter(code=cand.code).order_by("-revision")
    )
    return render(
        request,
        "qi/detail.html",
        {
            "page": f"Candidate {cand.code} r{cand.revision}",
            "cand": cand,
            "options": list(enumerate(cand.options)),
            "events": events,
            "revisions": revisions,
            "can_review": request.user.has_perm("intelligence.review_candidate"),
        },
    )


@require_POST
def qi_review(request, candidate_id):
    _check_staff_view(request.user)
    decision = request.POST.get("decision", "")
    notes = request.POST.get("notes", "")
    try:
        qi_service.review_candidate(request.user, candidate_id, decision, notes)
        messages.success(request, f"Review recorded: {decision}.")
    except (Failure, PermissionDenied) as exc:
        messages.error(request, f"Review blocked: {exc}")
    return redirect("qi_detail", candidate_id=candidate_id)


@require_POST
def qi_handoff(request, candidate_id):
    _check_staff_view(request.user)
    try:
        cand, batch = qi_service.handoff_to_import(request.user, candidate_id)
        messages.success(
            request,
            f"Handed off to canonical bank as Pending (Batch {batch.token}). Independent approval still required.",
        )
    except (Failure, PermissionDenied) as exc:
        messages.error(request, f"Import handoff blocked: {exc}")
    return redirect("qi_detail", candidate_id=candidate_id)
