"""Student journey views: onboarding steps 1-7, confidence matrix, full-syllabus
diagnostic blueprint, baseline report, roadmap confirm, and Continue Learning.
"""

from __future__ import annotations

import json

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from . import auth_service, diagnostics, journey_service, planner
from .locking import lock_student
from .models import (
    PlanningPreferences,
    Profile,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)


def _require_verified(request):
    if not auth_service.email_verified_or_legacy(request.user):
        return redirect("verify_email_notice")
    return None


def onboarding_home(request):
    gate = _require_verified(request)
    if gate:
        return gate
    ob = journey_service.get_or_create_onboarding(request.user)
    routes = {
        1: "onboarding_profile",
        2: "onboarding_availability",
        3: "onboarding_confidence",
        4: "onboarding_diagnostic",
        5: "baseline_report",
        6: "onboarding_roadmap",
        7: "onboarding_profile",
    }
    if 7 in (ob.completed_steps or []):
        return redirect("/")
    return redirect(routes.get(ob.current_step, "onboarding_profile"))


def onboarding_profile(request):
    """Step 1: Target exam, year, class status, prep history, target score, language."""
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
        profile.name = (request.POST.get("name") or profile.name).strip()[
            :60
        ] or request.user.username
        raw_year = (request.POST.get("exam_year") or "").strip()
        profile.exam_year = int(raw_year) if raw_year.isdigit() else 2027
        raw_target = (request.POST.get("target") or "").strip()
        profile.target = int(raw_target) if raw_target.isdigit() else None
        lang = request.POST.get("language") or "Hinglish"
        if lang in ("English", "Hindi", "Hinglish"):
            profile.language = lang
        profile.coaching = (request.POST.get("coaching") or "").strip()[:150]
        profile.save()

        ob.class_status = (request.POST.get("class_status") or "").strip()[:24]
        ob.prep_history = (request.POST.get("prep_history") or "").strip()[:300]
        ob.previous_exam_result = (
            request.POST.get("previous_exam_result") or ""
        ).strip()[:120]
        ob.completed_syllabus = (request.POST.get("completed_syllabus") or "").strip()[
            :1500
        ]
        ob.save()
        journey_service.mark_step_complete(request.user, 1)
        messages.success(request, "Academic profile saved.")
        return redirect("onboarding_availability")

    return render(
        request,
        "journey/onboarding_profile.html",
        {
            "title": "Academic profile",
            "step": 1,
            "profile": profile,
            "ob": ob,
        },
    )


def onboarding_availability(request):
    """Step 2: Daily study time, weekly days, rest days, exam/syllabus target dates."""
    gate = _require_verified(request)
    if gate:
        return gate
    profile, _ = Profile.objects.get_or_create(
        user=request.user, defaults={"name": request.user.username}
    )
    prefs, _ = PlanningPreferences.objects.get_or_create(user=request.user)
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        raw_min = (request.POST.get("minutes") or "").strip()
        if raw_min.isdigit():
            profile.minutes = max(15, min(1440, int(raw_min)))
        raw_wknd = (request.POST.get("weekend_minutes") or "").strip()
        prefs.weekend_minutes = (
            max(0, min(1440, int(raw_wknd))) if raw_wknd.isdigit() else None
        )
        raw_sess = (request.POST.get("session_minutes") or "").strip()
        if raw_sess.isdigit():
            prefs.session_minutes = max(15, min(180, int(raw_sess)))
        raw_brk = (request.POST.get("break_minutes") or "").strip()
        if raw_brk.isdigit():
            prefs.break_minutes = max(5, min(60, int(raw_brk)))
        profile.routine = (request.POST.get("routine") or "").strip()[:1000]
        profile.save()
        prefs.save()
        raw_days = (request.POST.get("weekly_days") or "").strip()
        if raw_days.isdigit():
            ob.weekly_days = max(1, min(7, int(raw_days)))
            ob.save(update_fields=["weekly_days", "updated"])
        journey_service.mark_step_complete(request.user, 2)
        messages.success(request, "Study availability saved.")
        return redirect("onboarding_confidence")

    return render(
        request,
        "journey/onboarding_availability.html",
        {
            "title": "Study availability",
            "step": 2,
            "profile": profile,
            "prefs": prefs,
            "ob": ob,
        },
    )


def onboarding_confidence(request):
    """Step 3: Full-syllabus searchable chapter confidence matrix (ZERO arbitrary defaults!)."""
    gate = _require_verified(request)
    if gate:
        return gate
    version = journey_service.active_syllabus_version(request.GET.get("version"))
    ob = journey_service.get_or_create_onboarding(request.user)
    summary = journey_service.confidence_summary(request.user, version)
    if request.method == "POST":
        if not version or summary["total"] == 0:
            messages.warning(
                request,
                "No canonical syllabus chapters are imported on this database yet. You can continue to the dashboard or ask staff to import the verified syllabus.",
            )
            journey_service.mark_step_complete(request.user, 3)
            return redirect("onboarding_diagnostic")
        if request.POST.get("action") == "confirm":
            if not summary["all_done"]:
                messages.warning(
                    request,
                    f"Please rate or mark the remaining {summary['remaining']} chapters before starting the baseline diagnostic.",
                )
            else:
                ob.confidence_confirmed_at = timezone.now()
                ob.save(update_fields=["confidence_confirmed_at", "updated"])
                journey_service.mark_step_complete(request.user, 3)
                messages.success(request, "Chapter confidence matrix confirmed!")
                return redirect("onboarding_diagnostic")
    return render(
        request,
        "journey/confidence_matrix.html",
        {
            "title": "Chapter confidence",
            "step": 3,
            "summary": summary,
            "ob": ob,
            "active_subject": request.GET.get("subject", "Physics"),
        },
    )


def save_confidence_api(request):
    """Owner-scoped JSON autosave endpoint for a single chapter rating."""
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
    """Step 4: Versioned full-syllabus adaptive diagnostic blueprint & honest coverage launcher."""
    gate = _require_verified(request)
    if gate:
        return gate
    from .preview import can_use_preview

    allow_preview = can_use_preview(request.user)
    mode = request.session.get("workspace", "Preview" if allow_preview else "Demo")
    if mode == "Preview" and not allow_preview:
        mode = "Demo"
    version = journey_service.active_syllabus_version()
    plan = journey_service.build_chapter_blueprint_plan(request.user, version, mode)
    active_diag = request.user.diagnostics.filter(ended=None).first()
    ob = journey_service.get_or_create_onboarding(request.user)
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
            "plan": plan,
            "active_diag": active_diag,
            "policy": diagnostics.policy(),
            "workspace": mode,
            "allow_preview": allow_preview,
        },
    )


def baseline_report(request):
    """Step 5: Printable chapter-wise proficiency vs confidence report."""
    gate = _require_verified(request)
    if gate:
        return gate
    mode = request.session.get("workspace", "Demo")
    version = journey_service.active_syllabus_version(request.GET.get("version"))
    report = journey_service.build_baseline_report(request.user, version, mode)
    subj_filter = (request.GET.get("subject") or "").strip()
    if subj_filter:
        report_rows = [r for r in report["rows"] if r["subject"] == subj_filter]
    else:
        report_rows = report["rows"]
    if request.method == "POST":
        journey_service.mark_step_complete(request.user, 5)
        return redirect("onboarding_roadmap")
    return render(
        request,
        "journey/baseline_report.html",
        {
            "title": "Academic Baseline Report",
            "step": 5,
            "report": report,
            "rows": report_rows,
            "subject_filter": subj_filter,
            "workspace": mode,
        },
    )


def onboarding_roadmap(request):
    """Step 6: Preview & confirm study roadmap atomically via existing study.planner."""
    gate = _require_verified(request)
    if gate:
        return gate
    mode = request.session.get("workspace", "Demo")
    preview = journey_service.build_roadmap_preview(request.user, mode)
    ob = journey_service.get_or_create_onboarding(request.user)
    if request.method == "POST":
        from django.db import transaction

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
                reason="Initial personalized roadmap",
                snapshot=plan_data,
            )
            ob.roadmap_confirmed_at = timezone.now()
            ob.save(update_fields=["roadmap_confirmed_at", "updated"])
        journey_service.mark_step_complete(request.user, 6)
        journey_service.mark_step_complete(request.user, 7)
        messages.success(request, "Your personalized roadmap is active!")
        return redirect("/")
    return render(
        request,
        "journey/onboarding_roadmap.html",
        {
            "title": "Personalized Roadmap",
            "step": 6,
            "preview": preview,
            "workspace": mode,
        },
    )


def continue_learning_view(request):
    """Unified Continue Learning redirector using authoritative learning engines."""
    mode = request.session.get("workspace", "Demo")
    rec = journey_service.continue_learning(request.user, mode)
    return redirect(rec["url"])
