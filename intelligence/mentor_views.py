"""Authenticated Django views for the Phase 5B AI Mentor workspace (/mentor/)."""

import uuid

from django.contrib import messages
from django.db import DatabaseError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_POST

from study import diagnostics as dx
from study import mastery
from study.models import Concept

from . import mentor, mentor_memory
from .mentor_context import build_context
from .mentor_modes import DIFFICULTIES, HINT_STYLES, LANGUAGES, MODES
from .models import MentorTurn
from .providers import Failure, availability, enabled


def _workspace(request):
    from study.workspace_resolver import resolve_workspace

    return resolve_workspace(request)


def _safe_next(request):
    target = (request.POST.get("next") or "").strip()
    if target.startswith("/mentor/") and "://" not in target and "\\" not in target:
        return target
    return "mentor"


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


@sensitive_post_parameters("query", "note", "summary")
@never_cache
@require_http_methods(["GET", "POST"])
def mentor_home(request, session_id=None):
    workspace = _workspace(request)
    if workspace not in ("Demo", "Preview", "Reviewed"):
        return render(
            request,
            "mentor.html",
            {
                "page": "AI Mentor",
                "workspace": workspace,
                "active": False,
                "blocked_workspace": True,
                "modes": MODES,
                "languages": LANGUAGES,
                "difficulties": DIFFICULTIES,
                "hint_styles": HINT_STYLES,
            },
        )
    ai_active = enabled()
    assessment_locked = (
        request.user.attempt_set.filter(submitted=None).exists()
        or request.user.diagnostics.filter(ended=None).exists()
    )
    academic_ready = workspace in ("Demo", "Preview") or bool(dx.policy()["ready"])
    result = None
    sessions = []
    current_session = None
    turns = []
    notes = []
    pref = None
    context_card = None
    selected_mode = (
        request.GET.get("mode") if request.GET.get("mode") in MODES else "learn_basics"
    )
    selected_concept = request.GET.get("concept") or None
    concepts = _safe_concepts(workspace)
    db_error = False

    try:
        pref = mentor_memory.get_preferences(request.user)
        sessions = mentor_memory.list_sessions(request.user, workspace)
        notes = mentor_memory.list_notes(request.user, workspace)
        if session_id is not None:
            current_session = mentor_memory.get_session(
                request.user, workspace, session_id
            )
            if not current_session:
                return HttpResponse("Session not found.", status=404)
            selected_mode = current_session.mode
            if not selected_concept and current_session.concept_id:
                selected_concept = current_session.concept_id

        if request.method == "POST":
            mode = request.POST.get("mode", selected_mode)
            if mode not in MODES:
                mode = "learn_basics"
            selected_mode = mode
            concept_code = (
                request.POST.get("concept") or selected_concept or ""
            ).strip() or None
            selected_concept = concept_code
            language = request.POST.get("language") or pref.language
            request_id = (request.POST.get("request_id") or "").strip()[:64] or None
            result = mentor.ask(
                request.user,
                workspace,
                request.POST.get("query", ""),
                mode=mode,
                language=language,
                concept_code=concept_code,
                session_id=current_session.pk if current_session else None,
                request_id=request_id,
                persist=True,
            )
            if result.get("session_id") and not current_session:
                return redirect("mentor_session", session_id=result["session_id"])
            if result.get("session_id"):
                current_session = mentor_memory.get_session(
                    request.user, workspace, result["session_id"]
                )
            sessions = mentor_memory.list_sessions(request.user, workspace)

        if current_session:
            turns = list(
                MentorTurn.objects.filter(session=current_session, redacted=False)
                .select_related("feedback")
                .order_by("position")
            )
        if not assessment_locked:
            ctx = build_context(
                request.user,
                workspace,
                concept_code=selected_concept,
                mode_key=selected_mode,
                session=current_session,
            )
            context_card = ctx["local"]
    except DatabaseError:
        db_error = True
        result = {"status": "unavailable", "evidence_available": False, "citations": []}
    except Failure as exc:
        result = {"status": exc.code, "evidence_available": False, "citations": []}

    return render(
        request,
        "mentor.html",
        {
            "page": "AI Mentor",
            "workspace": workspace,
            "active": ai_active and not db_error,
            "db_error": db_error,
            "blocked_workspace": False,
            "assessment_locked": assessment_locked,
            "academic_ready": academic_ready,
            "providers": availability(),
            "sessions": sessions,
            "current_session": current_session,
            "turns": turns,
            "notes": notes,
            "pref": pref,
            "concepts": concepts,
            "selected_concept": selected_concept,
            "selected_mode": selected_mode,
            "modes": MODES,
            "languages": LANGUAGES,
            "difficulties": DIFFICULTIES,
            "hint_styles": HINT_STYLES,
            "context_card": context_card,
            "result": result,
            "request_token": uuid.uuid4().hex,
        },
    )


@require_POST
def mentor_new(request):
    workspace = _workspace(request)
    if workspace not in ("Demo", "Reviewed"):
        return HttpResponse("Switch to Demo or Reviewed workspace.", status=400)
    mode = request.POST.get("mode", "learn_basics")
    concept_code = (request.POST.get("concept") or "").strip() or None
    try:
        session = mentor_memory.create_session(
            request.user, workspace, mode=mode, concept=concept_code
        )
    except (Failure, DatabaseError):
        messages.error(request, "Could not create a new mentor session.")
        return redirect("mentor")
    return redirect("mentor_session", session_id=session.pk)


@require_POST
def mentor_preferences(request):
    try:
        mentor_memory.update_preferences(
            request.user,
            language=request.POST.get("language") or None,
            difficulty=request.POST.get("difficulty") or None,
            hint_style=request.POST.get("hint_style") or None,
            memory_enabled=request.POST.get("memory_enabled") == "on",
        )
        messages.success(request, "Mentor preferences saved.")
    except (Failure, DatabaseError):
        messages.error(request, "Invalid mentor preferences.")
    return redirect(_safe_next(request))


@require_POST
def mentor_delete_session(request, session_id):
    workspace = _workspace(request)
    try:
        mentor_memory.delete_session(request.user, workspace, session_id, purge=True)
        messages.success(request, "Conversation deleted.")
    except (Failure, DatabaseError):
        messages.error(request, "Could not delete conversation.")
    return redirect("mentor")


@sensitive_post_parameters("summary")
@require_POST
def mentor_edit_summary(request, session_id):
    workspace = _workspace(request)
    try:
        mentor_memory.edit_summary(
            request.user, workspace, session_id, request.POST.get("summary", "")
        )
        messages.success(request, "Session summary updated.")
    except (Failure, DatabaseError):
        messages.error(
            request, "Could not update summary. Remove unsafe text or shorten it."
        )
    return redirect("mentor_session", session_id=session_id)


@sensitive_post_parameters("text")
@require_POST
def mentor_add_note(request):
    workspace = _workspace(request)
    concept_code = (request.POST.get("concept") or "").strip() or None
    try:
        mentor_memory.add_note(
            request.user,
            workspace,
            request.POST.get("text", ""),
            kind=request.POST.get("kind", "preference"),
            concept=concept_code,
        )
        messages.success(request, "Memory note saved (does not alter mastery).")
    except (Failure, DatabaseError):
        messages.error(request, "Could not save memory note.")
    return redirect(_safe_next(request))


@require_POST
def mentor_manage_note(request, note_id):
    workspace = _workspace(request)
    action = request.POST.get("action", "delete")
    try:
        if action == "toggle_off":
            mentor_memory.toggle_note(request.user, workspace, note_id, False)
        elif action == "toggle_on":
            mentor_memory.toggle_note(request.user, workspace, note_id, True)
        else:
            mentor_memory.delete_note(request.user, workspace, note_id)
        messages.success(request, "Memory note updated.")
    except (Failure, DatabaseError):
        messages.error(request, "Could not update memory note.")
    return redirect(_safe_next(request))


@require_POST
def mentor_clear_memory(request):
    workspace = _workspace(request)
    if request.POST.get("confirm") != "yes":
        messages.error(request, "Confirm deletion to clear mentor memory.")
        return redirect("mentor")
    try:
        mentor_memory.clear_all_memory(request.user, workspace)
        messages.success(request, "All mentor memory cleared for this workspace.")
    except (Failure, DatabaseError):
        messages.error(request, "Could not clear mentor memory.")
    return redirect("mentor")


@sensitive_post_parameters("note")
@require_POST
def mentor_feedback(request, turn_id):
    workspace = _workspace(request)
    session_id = request.POST.get("session_id")
    try:
        mentor_memory.record_feedback(
            request.user,
            workspace,
            turn_id,
            request.POST.get("rating", ""),
            difficulty=request.POST.get("difficulty", ""),
            note=request.POST.get("note", ""),
        )
        messages.success(
            request, "Feedback saved. It does not change grades or mastery."
        )
    except (Failure, DatabaseError):
        messages.error(request, "Could not save feedback.")
    if session_id and session_id.isdigit():
        return redirect("mentor_session", session_id=int(session_id))
    return redirect("mentor")
