"""Preview, accept and execute owner-scoped planning decisions."""

import hashlib
import json
from datetime import datetime

from django import forms
from django.core import signing
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import planner
from .coaching import change
from .locking import lock_student
from .models import (
    AcademicSource,
    CoachingActivity,
    DailyAvailability,
    Dependency,
    DiagnosticPolicy,
    Enrollment,
    MasteryPolicy,
    Mistake,
    PlannedWork,
    PlanningPolicy,
    PlanningPreferences,
    Question,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)
from .views import issue_check


def inputs(user, mode):
    """Detect invalidation without replaying learning history on page reads."""
    queries = [
        Enrollment.objects.filter(user=user, workspace=mode).values_list(
            "pk", "revision"
        ),
        CoachingActivity.objects.filter(
            enrollment__user=user, enrollment__workspace=mode
        ).values_list("pk", "revision"),
        PlanningPreferences.objects.filter(user=user).values_list(),
        PlannedWork.objects.filter(user=user, workspace=mode).values_list(
            "pk", "status", "changed", "locked", "attempt_id", "reported_minutes"
        ),
        user.dailyavailability_set.values_list("date", "minutes"),
        user.attempt_set.filter(workspace=mode).values_list(
            "pk", "submitted", "correct", "invalid", "effective_id", "independent"
        ),
        user.attempt_set.filter(submitted=None).values_list("pk", "parked"),
        user.diagnostics.filter(workspace=mode).values_list(
            "pk", "revision", "ended", "outdated"
        ),
        Mistake.objects.filter(origin__user=user, origin__workspace=mode).values_list(
            "pk", "status", "recurrence_of_id"
        ),
        Question.objects.filter(demo=mode == "Demo").values_list(
            "pk",
            "state",
            "updated",
            "concept_id",
            "reserved",
            "reviewed_at",
            "reference_id",
        ),
        MasteryPolicy.objects.values_list("pk"),
        PlanningPolicy.objects.values_list("pk"),
    ]
    if mode != "Demo":
        queries.extend(
            [
                DiagnosticPolicy.objects.values_list("pk"),
                AcademicSource.objects.values_list(
                    "pk",
                    "verified",
                    "can_import",
                    "can_store",
                    "can_redistribute",
                    "checked",
                    "syllabus",
                    "category",
                ),
                SyllabusVersion.objects.values_list("pk", "updated", "state"),
                SyllabusNode.objects.values_list(
                    "pk", "updated", "review", "active", "resource", "concept_id"
                ),
                Dependency.objects.values_list(
                    "pk", "updated", "review", "kind", "source_id", "target_id"
                ),
            ]
        )
    signature = hashlib.sha256(str(user.profile.minutes).encode())
    for query in queries:
        for values in query.order_by("pk").iterator():
            signature.update(repr(values).encode())
    return signature.hexdigest()


def stamp(work):
    return f"{work.changed.isoformat()}/{len(work.events)}" if work and work.pk else ""


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def scope(request):
    from .workspace_resolver import resolve_workspace

    return dict(user=request.user, workspace=resolve_workspace(request))


def stale():
    return HttpResponse(
        "The plan or its inputs changed. Open the planner and preview an update.",
        status=409,
    )


def latest(request):
    return (
        StudyPlan.objects.filter(**scope(request), day=timezone.localdate())
        .order_by("-generation")
        .first()
    )


def display(request, record=None, draft=None, token=None):
    data = draft if draft is not None else record.snapshot if record else None
    works = {
        w.key: w
        for w in PlannedWork.objects.filter(**scope(request)).select_related("attempt")
    }
    progress = [
        dict(
            key=w.key,
            label=w.events[-1]["label"] if w.events else w.key,
            status=planner.status(w),
            attempt=w.attempt_id,
            minutes=w.reported_minutes,
            plan=w.events[-1]["plan"] if w.events else None,
        )
        for w in works.values()
        if planner.status(w) in ("Studying", "In progress")
        or timezone.localdate(w.changed) == timezone.localdate()
        and planner.status(w) != "Planned"
    ]
    rows = []
    completed = remaining = 0
    if data:
        for row in data["days"][0]["rows"]:
            work = works.get(row.get("key"))
            state = planner.status(work, timezone.localdate()) if work else "Planned"
            if row.get("key"):
                if state in ("Submitted", "Completed"):
                    completed += row["minutes"]
                elif state not in ("Skipped", "Invalidated", "Deferred"):
                    remaining += row["minutes"]
            rows.append(
                row
                | dict(
                    status=state,
                    locked=bool(work and work.locked),
                    attempt=work.attempt_id if work else None,
                    stamp=stamp(work),
                )
            )
    current = latest(request)
    timeline_sessions = []
    next_session_idx = None
    for row in rows:
        if not row.get("key"):
            timeline_sessions.append({"is_break": True, "row": row})
            continue
        subj = row.get("subject") or "General"
        is_coaching = bool(row.get("coaching"))
        can_group = (
            timeline_sessions
            and not timeline_sessions[-1].get("is_break")
            and not timeline_sessions[-1].get("is_coaching")
            and not is_coaching
            and timeline_sessions[-1]["subject"] == subj
        )
        if can_group:
            s = timeline_sessions[-1]
            s["end"] = row["end"]
            s["minutes"] += int(row.get("minutes") or 0)
            s["tasks"].append(row)
            if row["status"] in ("Submitted", "Completed"):
                s["done_count"] += 1
                s["done_minutes"] += int(row.get("minutes") or 0)
            if row["status"] in ("Planned", "In progress", "Studying"):
                s["has_open"] = True
        else:
            done_one = row["status"] in ("Submitted", "Completed")
            timeline_sessions.append(
                {
                    "is_break": False,
                    "is_coaching": is_coaching,
                    "subject": subj,
                    "start": row["start"],
                    "end": row["end"],
                    "minutes": int(row.get("minutes") or 0),
                    "tasks": [row],
                    "done_count": 1 if done_one else 0,
                    "done_minutes": int(row.get("minutes") or 0) if done_one else 0,
                    "has_open": row["status"] in ("Planned", "In progress", "Studying"),
                    "is_next": False,
                }
            )
    for idx, s in enumerate(timeline_sessions):
        if s.get("is_break"):
            continue
        s["total_count"] = len(s["tasks"])
        s["all_done"] = s["done_count"] == s["total_count"]
        s["progress_pct"] = (
            round(100 * s["done_count"] / s["total_count"]) if s["total_count"] else 0
        )
        purposes = list(dict.fromkeys(t.get("kind", "") for t in s["tasks"] if t.get("kind")))
        s["purpose_label"] = " · ".join(purposes[:2]) + (
            f" +{len(purposes) - 2}" if len(purposes) > 2 else ""
        )
        if next_session_idx is None and s["has_open"]:
            s["is_next"] = True
            next_session_idx = idx

    preview_diff = None
    if draft and data:
        delta = data.get("delta") or {}
        old_study = int(current.snapshot["days"][0]["study"]) if (current and current.snapshot.get("days")) else 0
        new_study = int(data["days"][0]["study"]) if data.get("days") else 0
        old_map = {
            r["key"]: r
            for r in (current.snapshot["days"][0]["rows"] if (current and current.snapshot.get("days")) else [])
            if r.get("key")
        }
        new_map = {r["key"]: r for r in rows if r.get("key")}
        grouped_changes = {}
        unchanged_n = 0
        for key, nr in new_map.items():
            orow = old_map.get(key)
            if not orow:
                grouped_changes.setdefault(nr.get("subject", "General"), []).append(
                    {"status": "Added", "name": nr.get("name", key), "kind": nr.get("kind", ""), "detail": f"New slot {nr['start']}–{nr['end']} ({nr['minutes']}m)"}
                )
            elif orow.get("start") != nr.get("start") or orow.get("end") != nr.get("end"):
                grouped_changes.setdefault(nr.get("subject", "General"), []).append(
                    {"status": "Moved", "name": nr.get("name", key), "kind": nr.get("kind", ""), "detail": f"{orow.get('start')}–{orow.get('end')} → {nr['start']}–{nr['end']}"}
                )
            else:
                unchanged_n += 1
        for key, orow in old_map.items():
            if key not in new_map:
                grouped_changes.setdefault(orow.get("subject", "General"), []).append(
                    {"status": "Moved to later day", "name": orow.get("name", key), "kind": orow.get("kind", ""), "detail": f"Was {orow.get('start')}–{orow.get('end')} (not deleted)"}
                )
        preview_diff = {
            "added": len(delta.get("added") or []),
            "removed": len(delta.get("removed") or []),
            "moved": len(delta.get("moved") or []),
            "unchanged": unchanged_n,
            "old_minutes": old_study,
            "new_minutes": new_study,
            "delta_minutes": new_study - old_study,
            "has_changes": bool(grouped_changes),
            "grouped": grouped_changes,
            "is_first_plan": current is None,
        }

    roadmap_days = []
    if data:
        for d in data.get("days", []):
            is_rest = (d.get("capacity", 0) == 0 and d.get("fixed", 0) == 0)
            subj_totals = d.get("subjects") or {}
            roadmap_days.append(
                d
                | {
                    "is_rest": is_rest,
                    "subject_totals": subj_totals,
                    "task_count": sum(1 for t in (d.get("rows") or []) if t.get("key")),
                }
            )

    total_today = completed + remaining
    today_pct = round(100 * completed / total_today) if total_today else 0
    return render(
        request,
        "planner.html",
        dict(
            page="Study planner",
            changed=record
            and record.snapshot.get("inputs") != inputs(request.user, record.workspace),
            events=[
                e
                for w in works.values()
                for e in w.events
                if record and e["plan"] == record.pk
            ],
            active=request.user.attempt_set.filter(submitted=None, parked=False)
            .values_list("pk", flat=True)
            .first(),
            next_task=next(
                (r for r in rows if r.get("key") and r["status"] == "Planned"), None
            ),
            overrides=request.user.dailyavailability_set.filter(
                date__gte=timezone.localdate()
            ).order_by("date")[:14],
            availability=OverrideForm(),
            data=data,
            rows=rows,
            timeline_sessions=timeline_sessions,
            preview_diff=preview_diff,
            roadmap_days=roadmap_days,
            today_pct=today_pct,
            study_blocks=planner.study_blocks(rows),
            progress=progress,
            record=record,
            current=current and record and current.pk == record.pk,
            draft=token,
            completed=completed,
            remaining=remaining,
            history=StudyPlan.objects.filter(**scope(request))
            .defer("snapshot")
            .order_by("-day", "-generation")[:30],
        ),
    )


def home(request, pk=None):
    if not hasattr(request.user, "profile"):
        return redirect("/settings/")
    if request.user.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    return display(
        request,
        get_object_or_404(StudyPlan, **scope(request), pk=pk)
        if pk
        else latest(request),
    )


@require_POST
@transaction.atomic
def generate(request):
    if request.POST.get("token"):
        # A first generation has no plan row to lock.
        lock_student(request.user)
    if not hasattr(request.user, "profile"):
        return redirect("/settings/")
    if request.user.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    user = request.user
    mode = scope(request)["workspace"]
    token = request.POST.get("token")
    reason = request.POST.get("reason", "Student requested an updated plan").strip()[
        :200
    ]
    if token:
        try:
            owner, workspace, stamp, expected, reason = signing.loads(
                token, salt="planner", max_age=900
            )
        except signing.BadSignature:
            return stale()
        at = datetime.fromisoformat(stamp)
        if (
            owner != user.pk
            or workspace != mode
            or timezone.localdate(at) != timezone.localdate()
        ):
            return stale()
        old = latest(request)
        if old and old.snapshot.get("accepted_digest") == expected:
            return redirect("planner")
    else:
        at = timezone.now()
    data = planner.build(user, mode, at=at)
    data["inputs"] = inputs(user, mode)
    fingerprint = digest(data)
    if not token:
        token = signing.dumps(
            [user.pk, mode, at.isoformat(), fingerprint, reason], salt="planner"
        )
        return display(request, draft=data, token=token)
    if fingerprint != expected:
        return stale()
    now = timezone.localtime()
    first = next((r for r in data["days"][0]["rows"] if "key" in r), None)
    if first and now.hour * 60 + now.minute > first["start_minute"]:
        return stale()
    if old and all(
        old.snapshot.get(k) == v for k, v in data.items() if k not in {"base", "delta"}
    ):
        return redirect("planner")
    data["accepted_digest"] = expected
    StudyPlan.objects.create(
        **scope(request),
        day=timezone.localdate(at),
        generation=(old.generation + 1 if old else 1),
        reason=reason,
        policy=data["policy"],
        snapshot=data,
    )
    return redirect("planner")


@require_POST
@transaction.atomic
def action(request, pk):
    lock_student(request.user)
    record = get_object_or_404(StudyPlan, **scope(request), pk=pk)
    key = request.POST.get("key", "")
    row = next(
        (r for r in record.snapshot["days"][0]["rows"] if r.get("key") == key), None
    )
    if not row:
        return stale()
    work = PlannedWork.objects.filter(**scope(request), key=key).first() or PlannedWork(
        **scope(request), key=key
    )
    command = request.POST.get("command")
    state = planner.status(work, timezone.localdate())
    if state == "In progress" and command == "start":
        return redirect("quiz", work.attempt_id)
    if record != latest(request) and not (
        state == "Studying" and command in ("complete", "defer")
    ):
        return stale()
    if stamp(work) != request.POST.get("stamp", ""):
        return stale()
    if state == "Planned":
        work.status = state
    if command == "lock" and state == "Planned":
        work.locked = not work.locked
    elif command == "defer" and state in ("Planned", "Studying"):
        work.status = "Deferred"
        work.locked = False
    elif command == "complete" and state == "Studying":
        try:
            minutes = int(request.POST.get("minutes", ""))
        except ValueError:
            return HttpResponse("Enter study minutes.", status=400)
        if not 0 <= minutes <= 1440:
            return HttpResponse(status=400)
        if row.get("coaching"):
            activity = (
                CoachingActivity.objects.select_for_update()
                .filter(
                    pk=row["coaching"],
                    enrollment__user=request.user,
                    enrollment__workspace=record.workspace,
                    enrollment__active=True,
                    cancelled=False,
                )
                .first()
            )
            if (
                not activity
                or activity.revision != row["revision"]
                or activity.done != row["offset"]
            ):
                return HttpResponse(
                    "Coaching changed. Stop this activity and preview again.",
                    status=409,
                )
            done = activity.done + row["minutes"]
            change(
                activity,
                request.user,
                "Student planner completion",
                progress="Completed" if done == activity.minutes else "Partial",
                done=done,
                caught_up=activity.kind != "Homework",
            )
        work.reported_minutes = minutes
        work.status = "Completed"
    elif command == "start" and state == "Planned":
        now = timezone.localtime()
        live = planner.build(request.user, record.workspace, at=now)
        today = live["days"][0]
        task = next((r for r in today["rows"] if r.get("key") == key), None)
        if (
            not task
            or task.get("revision") != row.get("revision")
            or live["policy"] != record.policy
            or live["mastery_policy"] != record.snapshot["mastery_policy"]
            or live["syllabus"] != record.snapshot["syllabus"]
            or any(
                task[k] != row[k]
                for k in (
                    "issue",
                    "requires",
                    "evidence",
                    "state",
                    "correct",
                    "resource",
                    "deps",
                    "minutes",
                )
            )
        ):
            return stale()
        if (
            task["requires"]
            and not PlannedWork.objects.filter(
                **scope(request), key=task["requires"], status="Completed"
            ).exists()
        ):
            return HttpResponse("Complete the linked study activity first.", status=409)
        minute = now.hour * 60 + now.minute
        if (
            not live["open_now"]
            or task["start_minute"] > minute + int(bool(now.second or now.microsecond))
            or row["start_minute"] > minute + int(bool(now.second or now.microsecond))
            or (task["due"] and datetime.fromisoformat(task["due"]) > now)
        ):
            return HttpResponse(
                "Your available slot begins at "
                + max(task["start"], row["start"])
                + ". Preview an update to reschedule.",
                status=409,
            )
        if PlannedWork.objects.filter(**scope(request), status="Studying").exists():
            return HttpResponse("Finish or defer the open study activity.", status=409)
        if task["item"]:
            q = get_object_or_404(Question, pk=task["item"])
            issue = (
                get_object_or_404(Mistake, origin__user=request.user, pk=task["issue"])
                if task["issue"]
                else None
            )
            response = issue_check(
                request.user,
                record.workspace,
                q,
                issue,
                revision=True,
                policy=live["mastery_policy"],
                plan=pk,
                due=task["due"],
            )
            work.attempt = request.user.attempt_set.get(submitted=None, parked=False)
        else:
            work.status = "Studying"
    else:
        return stale()
    work.events.append(
        dict(
            plan=pk,
            group=row["group"],
            label=row["kind"] + " · " + row["name"],
            command=command,
            at=timezone.now().isoformat(),
            status=planner.status(work),
            locked=work.locked,
            minutes=work.reported_minutes,
            attempt=work.attempt_id,
        )
    )
    work.save()
    if work.attempt_id:
        return response
    return redirect("planner")


class PreferencesForm(forms.ModelForm):
    class Meta:
        model = PlanningPreferences
        exclude = ["user"]
        widgets = {
            k: forms.DateInput(attrs={"type": "date"})
            for k in ("exam_date", "syllabus_target")
        }


@transaction.atomic
def settings_page(request):
    pref = PlanningPreferences.objects.filter(
        user=request.user
    ).first() or PlanningPreferences(user=request.user)
    form = PreferencesForm(
        request.POST if request.method == "POST" else None, instance=pref
    )
    if form.is_valid():
        form.save()
        return redirect("planner")
    return render(request, "form.html", dict(title="Planning preferences", form=form))


class OverrideForm(forms.Form):
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    minutes = forms.IntegerField(min_value=0, max_value=1440, required=False)


@require_POST
@transaction.atomic
def override(request):
    form = OverrideForm(request.POST)
    if not form.is_valid() or form.cleaned_data["date"] < timezone.localdate():
        return HttpResponse("Choose today or later and 0 to 1440 minutes.", status=400)
    day = form.cleaned_data["date"]
    minutes = form.cleaned_data["minutes"]
    if minutes is None:
        request.user.dailyavailability_set.filter(date=day).delete()
    else:
        DailyAvailability.objects.update_or_create(
            user=request.user, date=day, defaults={"minutes": minutes}
        )
    return redirect("planner")
