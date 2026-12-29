"""Authenticated Django views for the Phase 5G Personalized AI Teacher (/brain/)."""

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from study import mastery
from study.models import Concept

from .brain import (
    DEPTH_LEVELS,
    TEACHER_LANGUAGES,
    TEACHER_MODES,
    ask_brain,
    confirm_plan_proposal,
)
from .providers import enabled


def _workspace(request):
    from study.workspace_resolver import resolve_workspace

    return resolve_workspace(request)


def _safe_concepts(workspace):
    if workspace == "Demo":
        return list(
            Concept.objects.filter(version="demo-v1").order_by("subject", "name")
        )
    if workspace == "Preview":
        _, mapping = mastery.catalog("Preview")
        return list(Concept.objects.filter(pk__in=mapping).order_by("subject", "name"))
    _, mapping = mastery.catalog("Reviewed")
    return list(Concept.objects.filter(pk__in=mapping).order_by("subject", "name"))


@never_cache
@require_http_methods(["GET", "POST"])
def brain_home(request):
    workspace = _workspace(request)
    ai_active = enabled()
    result = None
    query = ""
    selected_mode = "learn_basics"
    selected_depth = "standard_neet"
    selected_lang = "Hinglish"
    selected_concept = ""
    if request.method == "POST":
        query = (request.POST.get("query") or "").strip()
        selected_mode = request.POST.get("mode") or selected_mode
        selected_depth = request.POST.get("depth") or selected_depth
        selected_lang = request.POST.get("language") or selected_lang
        selected_concept = (request.POST.get("concept") or "").strip()
        accepted = set(request.session.get("brain_accepted_proposals", []))
        result = ask_brain(
            request.user,
            workspace,
            query,
            concept_code=selected_concept or None,
            mode=selected_mode,
            depth=selected_depth,
            language=selected_lang,
            accepted_proposals=accepted,
        )
        if result.get("plan_proposal"):
            request.session["brain_last_proposal"] = result["plan_proposal"]
    return render(
        request,
        "brain.html",
        {
            "page": "Ask Orbit",
            "workspace": workspace,
            "ai_active": ai_active,
            "query": query,
            "result": result,
            "concepts": _safe_concepts(workspace),
            "teacher_modes": TEACHER_MODES,
            "depth_levels": DEPTH_LEVELS,
            "languages": TEACHER_LANGUAGES,
            "selected_mode": selected_mode,
            "selected_depth": selected_depth,
            "selected_lang": selected_lang,
            "selected_concept": selected_concept,
            "last_proposal": request.session.get("brain_last_proposal"),
        },
    )


@never_cache
@require_POST
def brain_confirm(request):
    workspace = _workspace(request)
    proposal = request.session.get("brain_last_proposal")
    if not proposal:
        messages.error(request, "No active proposal to confirm.")
        return redirect("brain")
    accepted = set(request.session.get("brain_accepted_proposals", []))
    outcome = confirm_plan_proposal(
        request.user,
        workspace,
        proposal,
        accepted_ids=accepted,
        apply_changes=True,
    )
    request.session["brain_accepted_proposals"] = sorted(accepted)[-25:]
    if outcome["status"] in ("applied", "confirmed", "already_confirmed"):
        messages.success(request, outcome["message"])
    else:
        messages.error(request, outcome["message"])
    if request.POST.get("format") == "json":
        return JsonResponse(outcome)
    return redirect("brain")
