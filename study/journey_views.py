"""Complete 9-step student journey views (Phase 48.7 + Phase 49).

Uses focused wizard layout (wizard_mode=True) during onboarding, unified
resolve_workspace() everywhere, zero fake data, strict isolation, and atomic
StudyPlan activation via study.planner.
"""

from __future__ import annotations

import json
from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from . import (
    auth_service,
    diagnostics,
    journey_service,
    journey_v2,
    planner,
)
from .locking import lock_student
from .models import (
    PlanningPreferences,
    PreviousNeetAttempt,
    Profile,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)
from .preview import can_use_preview
from .workspace_resolver import resolve_workspace


def _require_verified(request):
    if not auth_service.email_verified_or_legacy(request.user):
        return redirect("verify_email_notice")
    return None


def onboarding_home(request):
    gate = _require_verified(request)
    if gate:
        return gate
    ob = journey_service.get_or_create_onboarding(request.user)
    if 9 in (ob.completed_steps or []):
        return redirect("/")
    routes = {
        1: "onboarding_profile",
        2: "onboarding_attempts",
        3: "onboarding_confidence",
        4: "onboarding_diagnostic",
        5: "baseline_report",
        6: "onboarding_target",
        7: "onboarding_capacity",
        8: "onboarding_roadmap",
        9: "onboarding_profile",
    }
    return redirect(routes.get(ob.current_step, "onboarding_profile"))


def onboarding_profile(request):
    """Step 1: Personal & academic profile (minimal, no sensitive IDs/phones/medical data)."""
    gate = _require_verified(request)
    if gate:
        return gate
    profile, _ = Profile.objects.get_or_create(
        user=request.user,
        defaults={"name": request.user.first_name or request.user.username},
    )
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        if request.POST.get("skip_legacy") == "1":
            ob.dismissed_for_legacy = True
            ob.save(update_fields=["dismissed_for_legacy", "updated"])
            return redirect("/")
        profile.name = (request.POST.get("name") or profile.name).strip()[:60] or request.user.username
        raw_year = (request.POST.get("exam_year") or "").strip()
        profile.exam_year = int(raw_year) if raw_year.isdigit() else 2027
        lang = request.POST.get("language") or "Hinglish"
        if lang in ("English", "Hindi", "Hinglish"):
            profile.language = lang
        profile.coaching = (request.POST.get("coaching") or "").strip()[:150]
        profile.save()

        ob.full_name = (request.POST.get("full_name") or "").strip()[:120]
        ob.age_band = (request.POST.get("age_band") or "").strip()[:24]
        ob.class_status = (request.POST.get("class_status") or "").strip()[:24]
        pm = (request.POST.get("preparation_mode") or "").strip()
        if pm in ("Self-study", "Coaching", "Hybrid"):
            ob.preparation_mode = pm
        ob.prep_history = (request.POST.get("prep_history") or "").strip()[:300]
        ob.resources = (request.POST.get("resources") or "").strip()[:800]
        ob.difficulties = (request.POST.get("difficulties") or "").strip()[:800]
        ob.save()
        journey_service.mark_step_complete(request.user, 1)
        messages.success(request, "Personal and academic profile saved.")
        if request.POST.get("save_later") == "1":
            return redirect("/")
        return redirect("onboarding_attempts")

    return render(
        request,
        "journey/onboarding_profile.html",
        {
            "title": "Academic profile",
            "step": 1,
            "wizard_mode": True,
            "profile": profile,
            "ob": ob,
        },
    )


def onboarding_attempts(request):
    """Step 2: Dynamic previous NEET attempts (0 = first attempt, 1, 2, 3, or any higher number)."""
    gate = _require_verified(request)
    if gate:
        return gate
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        raw_cnt = (request.POST.get("previous_attempts_count") or "0").strip()
        cnt = max(0, min(15, int(raw_cnt))) if raw_cnt.isdigit() else 0
        if request.POST.get("action") == "resize":
            ob.previous_attempts_count = cnt
            ob.save(update_fields=["previous_attempts_count", "updated"])
            return redirect("onboarding_attempts")

        errors = []
        parsed_rows = []
        for idx in range(1, cnt + 1):
            yr_s = (request.POST.get(f"year_{idx}") or "").strip()
            tot_s = (request.POST.get(f"total_{idx}") or "").strip()
            phy_s = (request.POST.get(f"physics_{idx}") or "").strip()
            chm_s = (request.POST.get(f"chemistry_{idx}") or "").strip()
            bio_s = (request.POST.get(f"biology_{idx}") or "").strip()
            rk_s = (request.POST.get(f"rank_{idx}") or "").strip()
            ctx_s = (request.POST.get(f"context_{idx}") or "").strip()[:240]

            if not yr_s.isdigit() or not (2005 <= int(yr_s) <= 2030):
                errors.append(f"Attempt {idx}: enter a valid year (2005–2030).")
                continue

            def _opt(val, mx, label):
                if not val:
                    return None
                if not val.isdigit() or int(val) > mx:
                    errors.append(f"Attempt {idx}: {label} must be 0–{mx}.")
                    return None
                return int(val)

            parsed_rows.append(
                {
                    "attempt_number": idx,
                    "exam_year": int(yr_s),
                    "total_marks": _opt(tot_s, 720, "total marks"),
                    "physics_marks": _opt(phy_s, 180, "Physics"),
                    "chemistry_marks": _opt(chm_s, 180, "Chemistry"),
                    "biology_marks": _opt(bio_s, 360, "Biology"),
                    "rank": int(rk_s) if rk_s.isdigit() else None,
                    "preparation_context": ctx_s,
                }
            )

        if errors:
            for e in errors:
                messages.warning(request, e)
        else:
            with transaction.atomic():
                PreviousNeetAttempt.objects.filter(
                    user=request.user, attempt_number__gt=cnt
                ).delete()
                for row in parsed_rows:
                    anum = row.pop("attempt_number")
                    PreviousNeetAttempt.objects.update_or_create(
                        user=request.user, attempt_number=anum, defaults=row
                    )
                ob.previous_attempts_count = cnt
                ob.save(update_fields=["previous_attempts_count", "updated"])
            journey_service.mark_step_complete(request.user, 2)
            messages.success(request, "Previous attempt history saved.")
            return redirect("onboarding_confidence")

    existing = {
        a.attempt_number: a
        for a in PreviousNeetAttempt.objects.filter(user=request.user).order_by("attempt_number")
    }
    count = ob.previous_attempts_count or len(existing)
    if request.GET.get("count", "").isdigit():
        count = max(0, min(15, int(request.GET["count"])))
    slots = [
        {"number": i, "rec": existing.get(i)} for i in range(1, count + 1)
    ]
    analysis = journey_v2.compute_attempt_history_analysis(request.user)
    return render(
        request,
        "journey/onboarding_attempts.html",
        {
            "title": "Previous NEET attempts",
            "step": 2,
            "wizard_mode": True,
            "ob": ob,
            "count": count,
            "slots": slots,
            "analysis": analysis,
        },
    )


def onboarding_availability(request):
    """Legacy redirect kept compatible with old bookmarks -> Step 7 capacity."""
    return redirect("onboarding_capacity")


def onboarding_confidence(request):
    """Step 3: Full-syllabus searchable chapter confidence matrix (50 units, ZERO 50% defaults!)."""
    gate = _require_verified(request)
    if gate:
        return gate
    version = journey_service.active_syllabus_version(request.GET.get("version"))
    ob = journey_service.get_or_create_onboarding(request.user)
    summary = journey_service.confidence_summary(request.user, version)
    if request.method == "POST":
        if not version or summary["total"] == 0:
            journey_service.mark_step_complete(request.user, 3)
            return redirect("onboarding_diagnostic")
        if request.POST.get("action") == "confirm":
            if not summary["all_done"]:
                messages.warning(
                    request,
                    f"Please rate or mark the remaining {summary['remaining']} chapters before starting the diagnostic.",
                )
            else:
                ob.confidence_confirmed_at = timezone.now()
                ob.save(update_fields=["confidence_confirmed_at", "updated"])
                journey_service.mark_step_complete(request.user, 3)
                messages.success(request, "Chapter confidence map confirmed!")
                return redirect("onboarding_diagnostic")
    return render(
        request,
        "journey/confidence_matrix.html",
        {
            "title": "Chapter confidence",
            "step": 3,
            "wizard_mode": True,
            "summary": summary,
            "ob": ob,
            "active_subject": request.GET.get("subject", "Physics"),
        },
    )


def save_confidence_api(request):
    """Owner-scoped JSON autosave endpoint distinguishing explicit 0% vs unanswered vs not_studied."""
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        payload = json.loads(request.body.decode("utf-8"))
        version = SyllabusVersion.objects.get(code=payload["version"])
        node = SyllabusNode.objects.get(pk=int(payload["node_id"]), version=version)
        status = str(payload.get("status", "unanswered"))
        raw_conf = payload.get("confidence")
        conf_val = int(raw_conf) if raw_conf is not None and raw_conf != "" else None
        study_state = str(payload.get("study_state", "not_started"))
        rec = journey_service.save_chapter_confidence(
            user=request.user,
            version=version,
            node=node,
            status=status,
            confidence=conf_val,
            study_state=study_state,
        )
    except (
        KeyError,
        ValueError,
        TypeError,
        json.JSONDecodeError,
        SyllabusVersion.DoesNotExist,
        SyllabusNode.DoesNotExist,
        ValidationError,
    ) as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)
    summary = journey_service.confidence_summary(request.user, version)
    return JsonResponse(
        {
            "ok": True,
            "node_id": rec.node_id,
            "status": rec.status,
            "confidence": rec.confidence,
            "study_state": rec.study_state,
            "completed": summary["completed"],
            "total": summary["total"],
            "pct": summary["pct"],
            "remaining": summary["remaining"],
            "all_done": summary["all_done"],
            "subjects": {
                k: {"completed": v["completed"], "total": v["total"], "pct": v["pct"]}
                for k, v in summary["subjects"].items()
            },
        }
    )


def onboarding_diagnostic(request):
    """Step 4: Single 180-Q / 720-mark NEET-style baseline diagnostic tailored to chapter confidence."""
    from .models import ChapterConfidence, MockExamSession

    gate = _require_verified(request)
    if gate:
        return gate
    allow_preview = can_use_preview(request.user)
    mode = resolve_workspace(request)
    version = journey_service.active_syllabus_version()
    plan = journey_service.build_chapter_blueprint_plan(request.user, version, mode)
    active_diag = request.user.diagnostics.filter(ended=None).first()
    active_baseline_mock = (
        MockExamSession.objects.filter(
            user=request.user,
            blueprint__code="baseline_diagnostic_180_provisional",
            state="Running",
        )
        .order_by("-started_at")
        .first()
    )
    completed_baseline_mock = (
        MockExamSession.objects.filter(
            user=request.user,
            blueprint__code="baseline_diagnostic_180_provisional",
            state__in=("Submitted", "Expired"),
        )
        .order_by("-submitted_at")
        .first()
    )
    completed_diag = (
        request.user.diagnostics.filter(ended__isnull=False)
        .exclude(state="Cancelled")
        .order_by("-ended", "-pk")
        .first()
    )
    ob = journey_service.get_or_create_onboarding(request.user)
    if (
        request.method == "GET"
        and not active_diag
        and not active_baseline_mock
        and (completed_baseline_mock or completed_diag)
        and request.GET.get("retake") != "1"
    ):
        if 4 not in (ob.completed_steps or []):
            journey_service.mark_step_complete(request.user, 4)
        if completed_diag and not ob.baseline_session_id:
            ob.baseline_session = completed_diag
            ob.save(update_fields=["baseline_session", "updated"])
        return redirect("baseline_report")

    conf_summary = {"low": 0, "medium": 0, "high": 0, "unrated": 0}
    for row in ChapterConfidence.objects.filter(user=request.user):
        if row.status == "not_studied" or (row.confidence is not None and row.confidence < 40):
            conf_summary["low"] += 1
        elif row.confidence is not None and row.confidence >= 75:
            conf_summary["high"] += 1
        elif row.status == "rated" or row.status == "unsure":
            conf_summary["medium"] += 1
        else:
            conf_summary["unrated"] += 1

    if request.method == "POST":
        if request.POST.get("action") == "skip_to_report":
            journey_service.mark_step_complete(request.user, 4)
            return redirect("baseline_report")
        ws = request.POST.get("workspace", mode)
        if ws == "Preview" and not allow_preview:
            messages.warning(request, "Private Preview is not enabled for this account.")
            return redirect("onboarding_diagnostic")
        try:
            sess = diagnostics.begin(request.user, ws)
            ob.baseline_session = sess
            ob.save(update_fields=["baseline_session", "updated"])
            request.session["workspace"] = ws
            return redirect("diagnostic_session", sess.pk)
        except ValidationError as exc:
            messages.warning(request, " ".join(exc.messages))
    return render(
        request,
        "journey/onboarding_diagnostic.html",
        {
            "title": "Baseline diagnostic",
            "step": 4,
            "wizard_mode": True,
            "plan": plan,
            "active_diag": active_diag,
            "active_baseline_mock": active_baseline_mock,
            "conf_summary": conf_summary,
            "policy": diagnostics.policy(),
            "workspace": mode,
            "allow_preview": allow_preview,
        },
    )


def baseline_report(request):
    """Step 5: Analytical baseline report + versioned BaselineReportSnapshot persistence."""
    gate = _require_verified(request)
    if gate:
        return gate
    mode = resolve_workspace(request)
    version = journey_service.active_syllabus_version(request.GET.get("version"))
    report = journey_service.build_baseline_report(request.user, version, mode)
    hist_ctx = journey_v2.live_historical_context_summary()
    attempt_hist = journey_v2.compute_attempt_history_analysis(request.user)
    latest_diag = (
        request.user.diagnostics.filter(ended__isnull=False)
        .exclude(state="Cancelled")
        .order_by("-ended", "-pk")
        .first()
    )
    subj_filter = (request.GET.get("subject") or "").strip()
    report_rows = (
        [r for r in report["rows"] if r["subject"] == subj_filter]
        if subj_filter
        else report["rows"]
    )
    if request.method == "POST":
        journey_v2.persist_baseline_snapshot(request.user, version, mode)
        journey_service.mark_step_complete(request.user, 5)
        messages.success(request, "Baseline snapshot saved.")
        return redirect("onboarding_target")
    return render(
        request,
        "journey/baseline_report.html",
        {
            "title": "Academic Baseline Report",
            "step": 5,
            "wizard_mode": (request.GET.get("wizard") == "1") or not (
                getattr(request.user, "onboarding", None)
                and 9 in (request.user.onboarding.completed_steps or [])
            ),
            "report": report,
            "rows": report_rows,
            "subject_filter": subj_filter,
            "hist_ctx": hist_ctx,
            "attempt_hist": attempt_hist,
            "latest_diag": latest_diag,
            "workspace": mode,
        },
    )


def onboarding_target(request):
    """Step 6: Target NEET score & editable provisional exam date (ONLY after baseline!)."""
    gate = _require_verified(request)
    if gate:
        return gate
    profile, _ = Profile.objects.get_or_create(
        user=request.user, defaults={"name": request.user.username}
    )
    prefs, _ = PlanningPreferences.objects.get_or_create(user=request.user)
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        raw_t = (request.POST.get("target") or "").strip()
        if raw_t and (not raw_t.isdigit() or not (100 <= int(raw_t) <= 720)):
            messages.warning(request, "Target score must be between 100 and 720.")
        else:
            profile.target = int(raw_t) if raw_t else None
            raw_yr = (request.POST.get("exam_year") or "").strip()
            if raw_yr.isdigit() and 2026 <= int(raw_yr) <= 2032:
                profile.exam_year = int(raw_yr)
            profile.save()
            raw_dt = (request.POST.get("provisional_exam_date") or "").strip()
            if raw_dt:
                try:
                    d = date.fromisoformat(raw_dt)
                    ob.provisional_exam_date = d
                    prefs.exam_date = d
                    prefs.save(update_fields=["exam_date"])
                except ValueError:
                    messages.warning(request, "Invalid date format; keeping previous provisional date.")
            ob.target_score_confirmed_at = timezone.now()
            ob.save(update_fields=["provisional_exam_date", "target_score_confirmed_at", "updated"])
            journey_service.mark_step_complete(request.user, 6)
            messages.success(request, "Target score and provisional timeline saved.")
            return redirect("onboarding_capacity")

    tl = journey_v2.compute_timeline_and_target(request.user)
    return render(
        request,
        "journey/onboarding_target.html",
        {
            "title": "Target score & timeline",
            "step": 6,
            "wizard_mode": True,
            "profile": profile,
            "ob": ob,
            "tl": tl,
        },
    )


def onboarding_capacity(request):
    """Step 7: Daily study capacity, coaching anti-double-counting & interactive 3-8 hr/day scenarios."""
    gate = _require_verified(request)
    if gate:
        return gate
    profile, _ = Profile.objects.get_or_create(
        user=request.user, defaults={"name": request.user.username}
    )
    prefs, _ = PlanningPreferences.objects.get_or_create(user=request.user)
    ob = journey_service.get_or_create_onboarding(request.user)
    mode = resolve_workspace(request)
    version = journey_service.active_syllabus_version()

    if request.method == "POST":
        raw_wk = (request.POST.get("weekday_hours") or "").strip()
        raw_we = (request.POST.get("weekend_hours") or "").strip()
        try:
            wk_h = max(1.0, min(14.0, float(raw_wk))) if raw_wk else 4.0
            we_h = max(0.0, min(14.0, float(raw_we))) if raw_we else wk_h
        except ValueError:
            wk_h, we_h = 4.0, 4.0
        profile.minutes = int(round(wk_h * 60))
        profile.routine = (request.POST.get("routine") or "").strip()[:1000]
        profile.save()
        prefs.weekend_minutes = int(round(we_h * 60))
        raw_sess = (request.POST.get("session_minutes") or "").strip()
        if raw_sess.isdigit():
            prefs.session_minutes = max(15, min(180, int(raw_sess)))
        raw_brk = (request.POST.get("break_minutes") or "").strip()
        if raw_brk.isdigit():
            prefs.break_minutes = max(5, min(60, int(raw_brk)))
        prefs.save()
        ob.selected_capacity_hours = wk_h
        period = (request.POST.get("preferred_study_period") or "").strip()[:24]
        ob.preferred_study_period = period
        raw_rest = (request.POST.get("rest_days") or "").strip()[:60]
        day_aliases = {
            "mon": "Mon", "monday": "Mon",
            "tue": "Tue", "tuesday": "Tue",
            "wed": "Wed", "wednesday": "Wed",
            "thu": "Thu", "thursday": "Thu",
            "fri": "Fri", "friday": "Fri",
            "sat": "Sat", "saturday": "Sat",
            "sun": "Sun", "sunday": "Sun",
        }
        norm_rest = list(
            dict.fromkeys(
                day_aliases[x.strip().lower()]
                for x in raw_rest.split(",")
                if x.strip().lower() in day_aliases
            )
        )
        ob.rest_days = ",".join(norm_rest)
        prefs.rest_days = ob.rest_days
        # Sync preferred study period into real planner windows (avoid midnight default!)
        period_windows = {
            "morning": "* 06:00-12:00",
            "afternoon": "* 12:00-18:00",
            "evening": "* 17:00-22:30",
            "night": "* 20:00-23:45",
            "flexible": "* 06:00-23:00",
        }
        if period.lower() in period_windows:
            prefs.windows = period_windows[period.lower()]
        elif prefs.windows.strip() == "* 00:00-24:00":
            prefs.windows = "* 06:00-23:00"
        prefs.save(update_fields=["weekend_minutes", "session_minutes", "break_minutes", "rest_days", "windows"])
        ob.capacity_confirmed_at = timezone.now()
        ob.save(
            update_fields=[
                "selected_capacity_hours",
                "preferred_study_period",
                "rest_days",
                "capacity_confirmed_at",
                "updated",
            ]
        )
        journey_service.mark_step_complete(request.user, 7)
        messages.success(request, f"Sustainable capacity set to {wk_h:g} hr/day weekday ({we_h:g} hr/day weekend).")
        return redirect("onboarding_roadmap")

    rest_tokens = [x.strip() for x in (ob.rest_days or "").split(",") if x.strip()]
    scenarios = journey_v2.compute_capacity_scenarios(
        request.user,
        version,
        mode,
        custom_weekday_hours=ob.selected_capacity_hours,
        custom_weekend_hours=(prefs.weekend_minutes / 60.0) if prefs.weekend_minutes else None,
        rest_days_per_week=len(rest_tokens),
        rest_day_names=rest_tokens,
    )
    return render(
        request,
        "journey/onboarding_capacity.html",
        {
            "title": "Daily study capacity",
            "step": 7,
            "wizard_mode": True,
            "profile": profile,
            "prefs": prefs,
            "ob": ob,
            "scenarios": scenarios,
        },
    )


def onboarding_roadmap(request):
    """Step 8: Personalized master roadmap + atomic StudyPlan activation via study.planner."""
    gate = _require_verified(request)
    if gate:
        return gate
    mode = resolve_workspace(request)
    version = journey_service.active_syllabus_version()
    preview = journey_service.build_roadmap_preview(request.user, mode)
    master = journey_v2.build_master_roadmap_summary(request.user, version, mode)
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        with transaction.atomic():
            lock_student(request.user)
            plan_data = planner.build(request.user, mode)
            today = timezone.localdate()
            last = (
                StudyPlan.objects.filter(user=request.user, workspace=mode, day=today)
                .order_by("-generation")
                .first()
            )
            StudyPlan.objects.create(
                user=request.user,
                workspace=mode,
                day=today,
                generation=(last.generation + 1) if last else 1,
                policy=plan_data.get("policy", "planning-v1"),
                reason="Initial personalized master roadmap",
                snapshot=plan_data,
            )
            ob.roadmap_confirmed_at = timezone.now()
            ob.save(update_fields=["roadmap_confirmed_at", "updated"])
        journey_service.mark_step_complete(request.user, 8)
        journey_service.mark_step_complete(request.user, 9)
        messages.success(request, "Your personalized roadmap is active! Ready for today's study.")
        return redirect("/")
    return render(
        request,
        "journey/onboarding_roadmap.html",
        {
            "title": "Master Roadmap",
            "step": 8,
            "wizard_mode": True,
            "preview": preview,
            "master": master,
            "workspace": mode,
        },
    )


def continue_learning_view(request):
    """Unified Continue Learning redirector using authoritative learning engines."""
    mode = resolve_workspace(request)
    rec = journey_service.continue_learning(request.user, mode)
    return redirect(rec["url"])
