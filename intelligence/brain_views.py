"""Authenticated Django views for the Phase 5F Unified Orbit AI Brain (/brain/)."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .brain import ask_brain, confirm_plan_proposal
from .providers import enabled


def _workspace(request):
    ws = request.session.get("workspace", "Demo")
    return ws if ws in ("Demo", "Reviewed") else "Demo"


@never_cache
@require_http_methods(["GET", "POST"])
def brain_home(request):
    workspace = _workspace(request)
    ai_active = enabled()
    result = None
    query = ""
    if request.method == "POST":
        query = (request.POST.get("query") or "").strip()
        concept_code = (request.POST.get("concept") or "").strip() or None
        accepted = set(request.session.get("brain_accepted_proposals", []))
        result = ask_brain(
            request.user,
            workspace,
            query,
            concept_code=concept_code,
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
        request.user, workspace, proposal, accepted_ids=accepted
    )
    request.session["brain_accepted_proposals"] = sorted(accepted)[-25:]
    if outcome["status"] in ("confirmed", "already_confirmed"):
        messages.success(request, outcome["message"])
    else:
        messages.error(request, outcome["message"])
    # Safe JSON audit preview optional for programmatic callers
    if request.POST.get("format") == "json":
        from django.http import JsonResponse

        return JsonResponse(outcome)
    return redirect("brain")
