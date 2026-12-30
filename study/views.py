from random import SystemRandom

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from . import diagnostics as dx
from .content import MODES
from .engine import grade, queue
from .locking import lock_student
from .models import (
    Attempt,
    CoachingActivity,
    CoachingLog,
    DailyAvailability,
    DiagnosticItem,
    DiagnosticSession,
    LearningEvent,
    Mistake,
    Mock,
    PlanningPreferences,
    Profile,
    Question,
)


@transaction.atomic
def edit(request, kind, pk=None):
    model = {"Settings": Profile, "External mock": Mock, "Mistake": Mistake}[kind]
    instance = None
    if model == Profile:
        instance = Profile.objects.filter(user=request.user).first()
    if model == Mistake:
        if request.user.diagnostics.filter(ended=None, state="Running").exists():
            return redirect("diagnostics")
        instance = get_object_or_404(
            Mistake.objects.exclude(
                origin__diagnostic_item__isnull=False,
                origin__diagnostic_item__session__ended=None,
            ),
            origin__user=request.user,
            pk=pk,
        )
    Form = forms.modelform_factory(
        model,
        exclude=["user", "origin", "status", "retest", "retention"],
        widgets={"date": forms.DateInput(attrs={"type": "date"})},
    )
    form = Form(request.POST if request.method == "POST" else None, instance=instance)
    if form.is_valid():
        obj = form.save(commit=False)
        if model == Mistake:
            if obj.recurrence_of_id and (
                request.POST.get("separate")
                or obj.cause not in ("Unclassified", obj.recurrence_of.cause)
            ):
                obj.recurrence_of = None
                obj.status = "Correction assigned"
            obj.save(update_fields=["cause", "note", "recurrence_of", "status"])
        else:
            obj.user = request.user
            obj.save()
        return redirect("/review/" if model == Mistake else "/")
    return render(
        request,
        "form.html",
        dict(
            title="Set up your study day"
            if model == Profile and not instance
            else kind,
            form=form,
        ),
    )


@require_POST
def workspace(request):
    from .preview import can_use_preview

    mode = request.POST.get("workspace")
    if mode not in MODES:
        return HttpResponse(status=400)
    if mode == "Preview" and not can_use_preview(request.user):
        return HttpResponse("Private Preview access is disabled for this account.", status=403)
    if (
        request.user.attempt_set.filter(submitted=None, parked=False).exists()
        or request.user.diagnostics.filter(ended=None, state="Running").exists()
    ):
        messages.warning(
            request, "Finish the active check before switching workspaces."
        )
    else:
        request.session["workspace"] = mode
    next_url = request.POST.get("next", "")
    if next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(next_url)
    return redirect("/")


def home(request, page="Today"):
    user = request.user
    if not hasattr(user, "profile"):
        return redirect("/settings/")
    if user.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    from .preview import available_modes
    from .workspace_resolver import resolve_workspace

    mode = resolve_workspace(request)
    modes = available_modes(user)
    active = (
        user.attempt_set.filter(submitted=None, parked=False)
        .select_related("question")
        .first()
    )
    if active:
        mode = active.workspace
    rows = queue(user, mode)
    history = (
        user.attempt_set.filter(workspace=mode)
        .select_related("question__concept")
        .order_by("-submitted")
    )
    done = (
        history.exclude(submitted=None)
        .exclude(diagnostic_item__session__ended=None, diagnostic_item__isnull=False)
        .exclude(invalid=True, diagnostic_item__original__discarded=True)
    )
    issues = (
        Mistake.objects.filter(origin__user=user, origin__workspace=mode)
        .exclude(
            origin__diagnostic_item__isnull=False,
            origin__diagnostic_item__session__ended=None,
        )
        .select_related("origin__question__concept", "origin__effective")
        .prefetch_related("checks__question")
        .order_by("-pk")
    )
    minutes = (
        user.dailyavailability_set.filter(date=localdate())
        .values_list("minutes", flat=True)
        .first()
    )
    if minutes is None:
        minutes = user.profile.minutes
    today = list(
        user.attempt_set.filter(submitted__date=localdate())
        .exclude(invalid=True, diagnostic_item__original__discarded=True)
        .select_related("question")
    )
    used = sum(5 if a.question.purpose == "Retest" else 2 for a in today)
    capacity = max(0, minutes * 4 // 5 - used)
    task = next((r for r in rows if r["question"] and r["minutes"] <= capacity), None)

    # Phase 52: Built-in mocks alongside external mocks (read-only)
    from .models import MockExamSession

    builtin_mocks = list(
        MockExamSession.objects.filter(user=user, workspace=mode)
        .exclude(state="Running")
        .order_by("-submitted_at", "-started_at")[:5]
    ) if page in ("Today", "Progress") else []

    # Phase 52: Revision filters & search
    review_filter = (request.GET.get("status") or "pending").strip().lower()
    review_q = (request.GET.get("q") or "").strip()
    filtered_issues = issues
    if page == "Review":
        if review_filter == "pending":
            filtered_issues = issues.exclude(status__in=["Resolved", "Withdrawn"])
        elif review_filter == "due":
            filtered_issues = issues.filter(status__in=["Correction assigned", "Linked miss", "Reopened"])
        elif review_filter == "resolved":
            filtered_issues = issues.filter(status__in=["Resolved", "Provisionally resolved"])
        if review_q:
            from django.db.models import Q

            filtered_issues = filtered_issues.filter(
                Q(origin__question__concept__name__icontains=review_q)
                | Q(origin__question__concept__subject__icontains=review_q)
                | Q(origin__question__stem__icontains=review_q)
                | Q(cause__icontains=review_q)
            )

    # Phase 52: Subject performance summary for Analytics (/progress/)
    subject_summary = []
    if page == "Progress":
        by_s = {}
        for r in rows:
            s = r["concept"].subject
            d = by_s.setdefault(s, {"subject": s, "total": 0, "assessed": 0, "right": 0, "count": 0})
            d["total"] += 1
            if r["count"]:
                d["assessed"] += 1
                d["right"] += r["right"]
                d["count"] += r["count"]
        for d in by_s.values():
            d["accuracy_pct"] = round(100 * d["right"] / d["count"]) if d["count"] else None
            subject_summary.append(d)

    return render(
        request,
        "home.html",
        dict(
            page=page,
            workspace=mode,
            modes=modes,
            available=any(r["question"] or r["guided"] for r in rows),
            rows=rows[:6] if page == "Today" else rows,
            branch_tree=_safe_branch_tree(rows) if page in ("Today", "Practice") else [],
            total_rows=len(rows),
            task=task,
            active=active,
            done=done[:40] if page == "Progress" else done,
            issues=filtered_issues,
            total_issues=issues.count(),
            review_filter=review_filter,
            review_q=review_q,
            subject_summary=subject_summary,
            awaiting=issues.filter(status="Provisionally resolved").count(),
            opened=issues.filter(recurrence_of=None)
            .exclude(status__in=["Resolved", "Provisionally resolved", "Withdrawn"])
            .count(),
            due=sum(r["mode"] == "Retention" for r in rows),
            minutes=minutes,
            mocks=user.mock_set.order_by("-date", "-pk"),
            builtin_mocks=builtin_mocks,
            study_plan=user.studyplan_set.filter(day=localdate(), workspace=mode)
            .order_by("-generation")
            .first()
            if page == "Today"
            else None,
            continue_rec=_safe_continue(user, mode) if page == "Today" else None,
            completed=sum(a.workspace == mode for a in today),
            capacity=capacity,
            exam_days_left=_days_until_exam(user),
            target_score=user.profile.target,
            pyq_status=_safe_pyq_status(user, mode) if page == "Practice" else None,
            orchestrator_decision=_safe_orchestrator(user, mode) if page == "Today" else None,
        ),
    )


def _safe_orchestrator(user, mode):
    from .orchestrator import decide_next_activity

    return decide_next_activity(user, mode)


def _safe_branch_tree(rows):
    from .orchestrator import build_subject_tree

    return build_subject_tree(rows)


def _safe_pyq_status(user, mode):
    from .preview import can_use_preview

    if not user.is_active or (not user.is_staff and not can_use_preview(user)):
        return None
    from intelligence.pyq_engine import select_pyq_practice

    res = select_pyq_practice(user, mode, limit=1)
    return {"playable_count": res["count"], "complete_verified_papers": 0}


def _days_until_exam(user):
    ob = getattr(user, "onboarding", None)
    d = ob.provisional_exam_date if ob else None
    if not d:
        prefs = getattr(user, "planningpreferences", None)
        d = prefs.exam_date if prefs else None
    if not d:
        return None
    return max(0, (d - localdate()).days)


def _safe_continue(user, mode):
    from .journey_service import continue_learning

    return continue_learning(user, mode)


@require_POST
def time_today(request):
    day = localdate()
    if "undo" in request.POST:
        request.user.dailyavailability_set.filter(date=day).delete()
    else:
        try:
            value = int(request.POST["minutes"])
        except (ValueError, KeyError):
            return HttpResponse(status=400)
        if not 0 <= value <= 1440:
            return HttpResponse(status=400)
        DailyAvailability.objects.update_or_create(
            user=request.user, date=day, defaults={"minutes": value}
        )
    messages.info(
        request,
        "Replanned with 20% free. Longer tasks stay in Practice. Saved work is unchanged.",
    )
    return redirect("/")


@require_POST
@transaction.atomic
def start(request, code):
    lock_student(request.user)
    u = request.user
    if not hasattr(u, "profile"):
        return redirect("/settings/")
    if u.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    active = u.attempt_set.filter(submitted=None, parked=False).first()
    if active:
        return redirect("quiz", active.pk)
    from .preview import can_use_preview

    mode = request.session.get("workspace", "Demo")
    if mode == "Preview" and not can_use_preview(u):
        mode = "Demo"
        request.session["workspace"] = "Demo"
    target = request.POST.get("issue", "")
    row = next(
        (
            r
            for r in queue(u, mode)
            if r["concept"].pk == code
            and (str(r["issue"].pk) if r["issue"] else "") == target
        ),
        None,
    )
    candidates = [row["question"], row["guided"]] if row else []
    q = next(
        (
            item
            for item in candidates
            if item and str(item.pk) == request.POST.get("item")
        ),
        None,
    )
    if not q:
        messages.warning(
            request, "This check is unavailable or changed. Please review the queue."
        )
        return redirect("/practice/")
    if q.purpose == "Retest" and request.POST.get("completed") != "yes":
        return HttpResponse("Complete the correction first.", status=400)
    return issue_check(u, mode, q, row["issue"])


def issue_check(u, mode, q, target, **context):
    order = list(range(4))
    if q.shuffle_safe:
        SystemRandom().shuffle(order)
    a = u.attempt_set.create(
        workspace=mode,
        question=q,
        family=q.family,
        target=target,
        learning_context=dict(correction=q.purpose == "Retest", **context),
        option_order=order,
    )
    return redirect("quiz", a.pk)


def result_row(user, a):
    rows = [r for r in queue(user, a.workspace) if r["concept"] == a.question.concept]
    miss = getattr(a, "mistake", None)
    target = (miss.recurrence_of_id or miss.pk) if miss else a.target_id
    return next(
        (r for r in rows if r["issue"] and r["issue"].pk == target),
        rows[0] if rows else None,
    )


def learning(request, code=None):
    from .revision import plan

    u = request.user
    if u.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    from .preview import can_use_preview

    mode = request.session.get("workspace", "Demo")
    if mode == "Preview" and not can_use_preview(u):
        mode = "Demo"
        request.session["workspace"] = "Demo"
    data = plan(u, mode, code=code)
    if code and code not in data["states"]:
        return HttpResponse(status=404)
    history = []
    if code:
        history = (
            LearningEvent.objects.filter(
                attempt__user=u,
                attempt__workspace=mode,
                attempt__question__concept_id=code,
            )
            .exclude(
                attempt__diagnostic_item__isnull=False,
                attempt__diagnostic_item__session__ended=None,
            )
            .order_by("-pk")
        )
    return render(
        request,
        "learning.html",
        dict(
            page="Learning profile",
            mode=mode,
            data=data,
            blocked=Paginator(data["blocked"], 20).get_page(request.GET.get("page")),
            detail=data["states"].get(code),
            history=history,
        ),
    )


@require_POST
@transaction.atomic
def revise(request, code):
    from .revision import plan

    lock_student(request.user)
    u = request.user
    if not hasattr(u, "profile"):
        return redirect("/settings/")
    from .preview import can_use_preview

    mode = request.session.get("workspace", "Demo")
    if mode == "Preview" and not can_use_preview(u):
        mode = "Demo"
        request.session["workspace"] = "Demo"
    data = plan(u, mode, code=code)
    task = data["states"].get(code)
    if (
        not task
        or task["bucket"] != "actionable"
        or str(task["question_id"]) != request.POST.get("item")
    ):
        return HttpResponse(
            "Revision changed or blocked. Reload your learning profile.", status=409
        )
    q = Question.objects.get(pk=task["question_id"])
    if q.purpose == "Retest" and request.POST.get("completed") != "yes":
        return HttpResponse("Complete the correction first.", status=400)
    issue = (
        get_object_or_404(Mistake, origin__user=u, pk=task["issue_id"])
        if task["issue_id"]
        else None
    )
    return issue_check(
        u,
        mode,
        q,
        issue,
        revision=True,
        policy=data["policy"],
        due=task["due"].isoformat() if task["due"] else None,
    )


class ResponseForm(forms.Form):
    answer = forms.TypedChoiceField(
        choices=[(i, i) for i in range(4)], coerce=int, required=False, empty_value=None
    )
    confidence = forms.ChoiceField(
        choices=Attempt._meta.get_field("confidence").choices, required=False
    )
    revision = forms.IntegerField(min_value=0)


@transaction.atomic
def quiz(request, pk):
    lock_student(request.user)
    a = get_object_or_404(Attempt.objects.select_for_update(), user=request.user, pk=pk)
    if (
        not a.submitted
        and not a.parked
        and request.session.get("workspace", "Demo") != a.workspace
    ):
        request.session["workspace"] = a.workspace
    if not a.submitted and a.learning_context.get("revision"):
        from .mastery import catalog, eligible
        from .preview import can_use_preview

        version, mapping = catalog(a.workspace)
        if (
            (a.workspace == "Preview" and not can_use_preview(request.user))
            or (a.workspace not in ("Demo", "Preview") and not dx.policy()["ready"])
            or not eligible(a.workspace, version, mapping).filter(pk=a.question_id).exists()
        ):
            from django.utils.timezone import now

            a.invalid = True
            a.submitted = now()
            a.save(update_fields=["invalid", "submitted"])
            return HttpResponse(
                "Review no longer eligible. Response excluded.", status=409
            )
    saving = request.POST.get("action") == "save"
    item = DiagnosticItem.objects.filter(attempt=a).first()
    pulse = request.method == "POST" and request.POST.get("action") == "heartbeat"
    if pulse and (not item or a.submitted or a.parked):
        return HttpResponse(status=409)
    if item:
        s = DiagnosticSession.objects.select_for_update().get(pk=item.session_id)
        item.session = s
        item.attempt = a
        if (
            request.GET.get("view") == "prev"
            and a.submitted
            and not s.ended
        ):
            ordered = list(
                DiagnosticItem.objects.filter(session=s)
                .select_related("attempt")
                .order_by("position", "pk")
            )
            idx = next((i for i, it in enumerate(ordered) if it.pk == item.pk), None)
            prev_it = ordered[idx - 1] if idx and idx > 0 else None
            next_sub = (
                ordered[idx + 1]
                if idx is not None and idx + 1 < len(ordered) and ordered[idx + 1].attempt.submitted
                else None
            )
            curr_it = next((it for it in reversed(ordered) if not it.attempt.submitted), None)
            editable = s.state == "Running"
            if request.method == "POST":
                if not editable or saving:
                    return (
                        HttpResponse(status=409)
                        if saving
                        else redirect("diagnostic_session", s.pk)
                    )
                if not dx.eligible_delivery(item):
                    return redirect("diagnostic_session", s.pk)
                form = ResponseForm(request.POST)
                if not form.is_valid():
                    return HttpResponse("Invalid response", status=400)
                data = form.cleaned_data
                if a.revision != data["revision"]:
                    return HttpResponse("A newer response exists. Reload the question.", status=409)
                from datetime import timedelta

                old_answer, old_conf, old_correct = a.answer, a.confidence, a.correct
                action = request.POST.get("action")
                if action in ("skip", "unknown"):
                    new_answer = None
                    new_conf = "I don't know" if action == "unknown" else ""
                else:
                    new_answer = (
                        a.option_order[data["answer"]] if data["answer"] is not None else None
                    )
                    new_conf = data["confidence"]
                a.answer = new_answer
                a.confidence = new_conf
                a.correct = None if a.answer is None else a.answer == a.current.key
                a.independent = (
                    a.answer is not None
                    and a.confidence not in ("Guess", "I don't know")
                    and a.question.purpose != "Guided"
                )
                passed = bool(a.correct and a.independent)
                review_days = s.config.get("review_days", 3)
                a.due = localdate() + timedelta(days=review_days) if passed else None
                a.revision += 1
                a.save(
                    update_fields=[
                        "answer",
                        "confidence",
                        "correct",
                        "independent",
                        "due",
                        "revision",
                    ]
                )
                if old_answer != new_answer:
                    item.changes += 1
                    item.save(update_fields=["changes"])
                existing_m = Mistake.objects.filter(origin=a).first()
                if a.correct is False:
                    merge = dx.open_issue(a)
                    new_status = "Linked miss" if merge else "Correction assigned"
                    if existing_m:
                        if existing_m.status != new_status:
                            existing_m.status = new_status
                            existing_m.save(update_fields=["status"])
                    else:
                        Mistake.objects.create(
                            origin=a,
                            recurrence_of=merge,
                            status=new_status,
                        )
                elif existing_m and existing_m.status != "Withdrawn":
                    existing_m.status = "Withdrawn"
                    existing_m.save(update_fields=["status"])
                LearningEvent.objects.create(
                    attempt=a,
                    event=f"diagnostic_revised:{a.revision}"[:80],
                    policy="diagnostic-revise-v1",
                    before={
                        "answer": old_answer,
                        "confidence": old_conf,
                        "correct": old_correct,
                    },
                    after={
                        "answer": a.answer,
                        "confidence": a.confidence,
                        "correct": a.correct,
                        "revision": a.revision,
                    },
                )
                messages.success(request, "Answer updated.")
                if action == "save_and_return" and curr_it:
                    return redirect("quiz", curr_it.attempt_id)
                return redirect(f"{request.path}?view=prev")
            return render(
                request,
                "quiz_prev.html",
                dict(
                    a=a,
                    item=item,
                    editable=editable,
                    prev_item=prev_it,
                    next_submitted=next_sub,
                    current_item=curr_it,
                    levels=[
                        ("Guess", "Guessed"),
                        ("Unsure", "Unsure"),
                        ("Partially confident", "Fairly confident"),
                        ("Fully confident", "Very confident"),
                    ],
                ),
            )
        if not s.ended and (a.submitted or s.state != "Running"):
            return (
                HttpResponse(status=409)
                if saving
                else redirect("diagnostic_session", s.pk)
            )
        if not a.submitted and not dx.eligible_delivery(item):
            dx.discard(item)
            dx.stop(s, "Question eligibility changed. Unsubmitted response excluded.")
            dx.finish(s, "Partial")
            return (
                HttpResponse(status=409)
                if saving
                else redirect("diagnostic_session", s.pk)
            )
        if not a.submitted:
            dx.heartbeat(item)
            if pulse:
                return JsonResponse(dx.budget(s, dx.sequence(s)))
    if a.submitted:
        if saving:
            return HttpResponse(status=409)
        return render(
            request,
            "result.html",
            dict(
                a=a,
                item=item,
                row=result_row(request.user, a),
            ),
        )
    if request.method == "POST":
        form = ResponseForm(request.POST)
        if not form.is_valid():
            return HttpResponse("Invalid response", status=400)
        data = form.cleaned_data
        if a.revision != data["revision"]:
            return HttpResponse("A newer response exists. Reload the quiz.", status=409)
        previous = a.answer
        action = request.POST.get("action")
        a.answer = (
            a.option_order[data["answer"]] if data["answer"] is not None else None
        )
        a.confidence = data["confidence"]
        a.revision += 1
        if action == "skip" and a.learning_context.get("revision"):
            a.answer = None
            a.confidence = ""
        if item:
            if action in ("skip", "unknown"):
                a.answer = None
                a.confidence = "I don't know" if action == "unknown" else ""
            if previous is not None and a.answer != previous:
                item.changes += 1
                item.save(update_fields=["changes"])
            if action == "pause":
                a.save()
                dx.pause(s, item)
                return redirect("diagnostic_session", s.pk)
        if saving:
            a.save()
            return JsonResponse({"revision": a.revision})
        if item and action not in ("skip", "unknown", "pause") and a.answer is None:
            messages.warning(request, "Please choose an answer, or click Skip.")
            return redirect("quiz", pk)
        if item:
            grade(a, merge=dx.open_issue(a), review_days=s.config["review_days"])
            dx.record(item, a)
            if s.state == "Running" and not s.ended:
                next_item = dx.advance(s)
                if next_item:
                    return redirect("quiz", next_item.attempt_id)
            if s.ended and s.state != "Cancelled":
                from .journey_service import mark_step_complete
                from .models import StudentOnboarding

                ob = StudentOnboarding.objects.filter(user=request.user).first()
                if ob and 9 not in (ob.completed_steps or []):
                    mark_step_complete(request.user, 4)
                    return redirect("baseline_report")
            return redirect("diagnostic_session", s.pk)
        grade(a)
        return redirect("quiz", pk)
    prev_item = (
        DiagnosticItem.objects.filter(
            session=item.session, position__lt=item.position, attempt__submitted__isnull=False
        )
        .order_by("-position", "-pk")
        .first()
        if item
        else None
    )
    return render(
        request,
        "quiz.html",
        dict(
            a=a,
            item=item,
            prev_item=prev_item,
            b=dx.budget(s, dx.sequence(s)) if item else None,
            levels=[
                ("Guess", "Guessed"),
                ("Unsure", "Unsure"),
                ("Partially confident", "Fairly confident"),
                ("Fully confident", "Very confident"),
            ]
            if item
            else ResponseForm.base_fields["confidence"].choices,
        ),
    )


def export(request):
    u = request.user
    if u.diagnostics.filter(ended=None).exists():
        return HttpResponse(
            "Finish or end the diagnostic first to release results.", status=409
        )
    data = {
        name: list(q.order_by("pk").values())
        for name, q in dict(
            profile=Profile.objects.filter(user=u),
            diagnostics=u.diagnostics.all(),
            diagnostic_items=DiagnosticItem.objects.filter(session__user=u),
            attempts=u.attempt_set.all(),
            learning_events=LearningEvent.objects.filter(attempt__user=u),
            plans=u.studyplan_set.all(),
            enrollments=u.enrollment_set.all(),
            coaching=CoachingActivity.objects.filter(enrollment__user=u),
            coaching_history=CoachingLog.objects.filter(enrollment__user=u),
            planned_work=u.plannedwork_set.all(),
            planning_preferences=PlanningPreferences.objects.filter(user=u),
            mistakes=Mistake.objects.filter(origin__user=u),
            mocks=u.mock_set.all(),
            availability=u.dailyavailability_set.all(),
        ).items()
    }
    data["check_history"] = list(
        u.attempt_set.filter(target__isnull=False)
        .order_by("started", "pk")
        .values(
            "id",
            "target_id",
            "question__purpose",
            "question__concept_id",
            "question__version",
            "family",
            "submitted",
            "correct",
            "independent",
            "due",
        )
    )
    data["grade_changes"] = list(
        u.attempt_set.filter(changes__isnull=False)
        .order_by("pk", "changes__pk")
        .values(
            "pk",
            "changes__before",
            "changes__after",
            "changes__operation__reason",
            "changes__operation__created",
        )
    )
    return JsonResponse(
        data,
        headers={
            "Content-Disposition": "attachment; filename=study.json",
            "Cache-Control": "no-store",
        },
    )


@require_POST
@transaction.atomic
def erase(request):
    if (
        request.user.is_staff
        or not request.user.check_password(request.POST.get("password", ""))
        or request.POST.get("confirm") != "DELETE"
    ):
        messages.error(
            request,
            "Check the password and confirmation. Staff accounts cannot be deleted here.",
        )
        return redirect("/settings/")
    request.user.delete()
    request.session.flush()
    return redirect("/login/")
