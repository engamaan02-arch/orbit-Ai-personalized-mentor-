"""Phase 51F.1 — Student-Facing Persistent Mock Examination Views (/mocks/)."""

from __future__ import annotations

import json

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .mock_service import (
    CONFIDENCE_LEVELS,
    SUBJECT_ORDER,
    InsufficientSupplyError,
    build_active_question_payload,
    build_palette_rows,
    create_mock_session,
    finalize_mock_session,
    get_owned_session,
    mock_hub_context,
    save_mock_response,
    seconds_remaining,
)
from .models import MockExamItem
from .workspace_resolver import resolve_workspace


@require_GET
def mock_hub(request):
    workspace = resolve_workspace(request)
    ctx = mock_hub_context(request.user, workspace)
    return render(
        request,
        "mocks/hub.html",
        ctx | {"page": "Mock Exams", "workspace": workspace, "subjects": SUBJECT_ORDER},
    )


@require_POST
def mock_start(request):
    workspace = resolve_workspace(request)
    mode_kind = (request.POST.get("mode_kind") or "full").strip()
    if mode_kind not in ("full", "baseline_180", "subject", "chapter", "weak", "custom", "historical"):
        mode_kind = "full"
    subject_filter = (request.POST.get("subject") or "").strip()
    chapter_filter = (request.POST.get("chapter") or "").strip()
    raw_count = (request.POST.get("question_count") or "").strip()
    raw_dur = (request.POST.get("duration_minutes") or "").strip()
    q_count = int(raw_count) if raw_count.isdigit() else None
    dur = int(raw_dur) if raw_dur.isdigit() else None
    allow_partial = request.POST.get("allow_partial") == "1"
    hist_sid = (request.POST.get("historical_session_id") or "").strip()
    strict_timed = request.POST.get("strict_timed", "1") != "0"

    try:
        session = create_mock_session(
            request.user,
            workspace,
            mode_kind=mode_kind,
            subject_filter=subject_filter,
            chapter_filter=chapter_filter,
            question_count=q_count,
            duration_minutes=dur,
            strict_timed=strict_timed,
            historical_session_id=hist_sid,
            allow_partial_custom=allow_partial,
        )
    except InsufficientSupplyError as exc:
        messages.error(request, str(exc))
        return redirect("mock_hub")
    return redirect("mock_take", public_id=session.public_id)


@require_GET
def mock_take(request, public_id):
    session = get_owned_session(request.user, public_id)
    now_ts = timezone.now()
    if session.state == "Running" and now_ts >= session.expires_at:
        finalize_mock_session(request.user, session.public_id, reason="auto_expired", at=now_ts)
        return redirect("mock_result", public_id=session.public_id)
    if session.state != "Running":
        return redirect("mock_result", public_id=session.public_id)

    total = session.items.count()
    raw_pos = (request.GET.get("q") or "").strip()
    pos = int(raw_pos) if raw_pos.isdigit() else (session.current_position or 1)
    pos = max(1, min(max(1, total), pos))

    item = (
        MockExamItem.objects.select_related("response")
        .filter(session=session, position=pos)
        .first()
    )
    if item is None:
        return redirect("mock_hub")

    payload = build_active_question_payload(session, item)
    palette = build_palette_rows(session)
    by_subj_palette: dict[str, list[dict]] = {}
    for p in palette:
        by_subj_palette.setdefault(p["subject"], []).append(p)

    counts = {
        "answered": sum(1 for p in palette if p["status"] == "answered"),
        "answered_and_marked": sum(1 for p in palette if p["status"] == "answered_and_marked"),
        "marked_for_review": sum(1 for p in palette if p["status"] == "marked_for_review"),
        "unanswered": sum(1 for p in palette if p["status"] == "unanswered"),
    }
    return render(
        request,
        "mocks/take.html",
        {
            "page": session.title,
            "workspace": session.workspace,
            "session": session,
            "q": payload,
            "palette": palette,
            "by_subj_palette": by_subj_palette,
            "counts": counts,
            "seconds_remaining": seconds_remaining(session, at=now_ts),
            "confidence_levels": CONFIDENCE_LEVELS,
            "prev_pos": pos - 1 if pos > 1 else None,
            "next_pos": pos + 1 if pos < total else None,
            "exam_mode_ui": True,
        },
    )


@require_POST
def mock_save(request, public_id):
    try:
        data = json.loads(request.body.decode("utf-8")) if request.content_type == "application/json" else request.POST
    except ValueError:
        return JsonResponse({"accepted": False, "reason": "bad_json"}, status=400)

    raw_pos = str(data.get("position", "")).strip()
    if not raw_pos.isdigit():
        return JsonResponse({"accepted": False, "reason": "invalid_position"}, status=400)
    pos = int(raw_pos)

    raw_sel = data.get("selected_display")
    if raw_sel in ("", None, "null"):
        sel = None
    elif str(raw_sel).isdigit():
        sel = int(raw_sel)
    else:
        return JsonResponse({"accepted": False, "reason": "invalid_option"}, status=400)

    mark_val = data.get("marked_for_review")
    mark_bool = None if mark_val is None else str(mark_val).lower() in ("1", "true", "yes", "on")
    conf = data.get("confidence")
    conf_str = None if conf is None else str(conf)
    raw_delta = str(data.get("delta_seconds", "0")).strip()
    delta = int(raw_delta) if raw_delta.isdigit() else 0
    raw_next = str(data.get("next_position", "")).strip()
    nxt = int(raw_next) if raw_next.isdigit() else None

    result = save_mock_response(
        request.user,
        public_id,
        pos,
        selected_display=sel,
        mark_for_review=mark_bool,
        confidence=conf_str,
        delta_seconds=delta,
        next_position=nxt,
    )
    if request.content_type == "application/json" or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse(result)
    if not result["accepted"] and result.get("reason") in ("timer_expired_auto_submitted", "mock_already_submitted"):
        return redirect("mock_result", public_id=public_id)
    target = nxt or pos
    return redirect(f"/mocks/{public_id}/?q={target}")


def _mark_baseline_complete_if_needed(user, session):
    is_baseline = (
        session.blueprint_id
        and session.blueprint.code == "baseline_diagnostic_180_provisional"
    )
    if not is_baseline:
        return False, False
    from .journey_service import mark_step_complete
    from .models import StudentOnboarding

    ob = StudentOnboarding.objects.filter(user=user).first()
    pending = bool(ob and 9 not in (ob.completed_steps or []))
    if pending and 4 not in (ob.completed_steps or []):
        mark_step_complete(user, 4)
    return True, pending


@require_POST
def mock_submit(request, public_id):
    finalize_mock_session(request.user, public_id, reason="manual")
    session = get_owned_session(request.user, public_id)
    is_baseline, pending = _mark_baseline_complete_if_needed(request.user, session)
    if is_baseline and pending:
        return redirect("baseline_report")
    return redirect("mock_result", public_id=public_id)


@require_GET
def mock_result(request, public_id):
    session = get_owned_session(request.user, public_id)
    if session.state == "Running":
        if timezone.now() >= session.expires_at:
            finalize_mock_session(request.user, public_id, reason="auto_expired")
            session.refresh_from_db()
        else:
            messages.warning(request, "Submit your mock before viewing results and solutions.")
            return redirect("mock_take", public_id=session.public_id)

    is_baseline, pending = _mark_baseline_complete_if_needed(request.user, session)
    report = session.result_snapshot or {}
    return render(
        request,
        "mocks/result.html",
        {
            "page": f"Result · {session.title}",
            "workspace": session.workspace,
            "session": session,
            "report": report,
            "is_baseline_mock": is_baseline,
            "onboarding_pending": pending,
        },
    )
