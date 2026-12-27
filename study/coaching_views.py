"""Student-controlled schedule entry and activity reports."""

import json
from datetime import timedelta

from django.contrib import messages
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.forms.models import model_to_dict
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import coaching
from .locking import lock_student
from .models import CoachingActivity, CoachingLog, Enrollment
from .planner_views import digest, inputs, latest, scope


def error(exc):
    return HttpResponse(
        " ".join(exc.messages)
        if isinstance(exc, ValidationError)
        else "Invalid JSON or progress. Check the field examples.",
        content_type="text/plain",
        status=400,
    )


def courses(request):
    return Enrollment.objects.filter(**scope(request))


def overview(request):
    today = timezone.localdate()
    enrollments = courses(request)
    activities = (
        CoachingActivity.objects.filter(enrollment__in=enrollments)
        .select_related("enrollment")
        .order_by("start", "pk")
    )
    record = latest(request)
    hints = (
        record.snapshot.get("coaching", {})
        if record
        and record.snapshot.get("inputs") == inputs(request.user, record.workspace)
        else {}
    )
    week = []

    for a in activities:
        a.localday = timezone.localdate(a.start)
        a.remaining = max(0, a.minutes - a.done) if a.state != "Waived" else 0
        a.links = json.dumps(a.mapping)
        a.advice = hints.get(str(a.pk), [])
        a.overdue = a.end < timezone.now() and a.state not in coaching.TERMINAL | {
            "Cancelled"
        }
        if (
            a.kind != "Homework"
            and a.enrollment.active
            and a.state != "Cancelled"
            and today <= a.localday < today + timedelta(days=7)
        ):
            week.append(a)
        a.backlog = (
            a.enrollment.active
            and a.state not in coaching.TERMINAL | {"Cancelled"}
            and (
                a.kind == "Homework" or a.state in ("Partial", "Missed", "In progress")
            )
        )
    return render(
        request,
        "coaching.html",
        dict(
            page="Coaching",
            courses=enrollments,
            activities=activities,
            week=week,
            today=today,
            history=CoachingLog.objects.filter(enrollment__in=enrollments)
            .select_related("enrollment")
            .order_by("-pk")[:30],
        ),
    )


@transaction.atomic
def course(request, pk=None):
    if request.method == "POST":
        # Serialize case-insensitive duplicate checks, including the first batch.
        lock_student(request.user)
    if scope(request)["workspace"] == "Independent":
        return HttpResponse("Choose Demo or Reviewed for coaching.", status=400)
    instance = (
        get_object_or_404(courses(request), pk=pk)
        if pk
        else Enrollment(**scope(request))
    )
    form = coaching.CourseForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    if form.is_valid():
        if pk and request.POST.get("revision") != str(instance.revision):
            return HttpResponse("Course changed. Reload.", status=409)
        if (
            courses(request)
            .exclude(pk=pk)
            .filter(provider__iexact=instance.provider, batch__iexact=instance.batch)
            .exists()
        ):
            return HttpResponse("Already enrolled in this batch.", status=400)
        if pk:
            instance.revision += 1
        form.save()
        coaching.log(
            instance,
            request.user,
            "Course",
            json.loads(json.dumps(model_to_dict(instance), default=str)),
        )
        return redirect("coaching")
    return render(
        request,
        "coaching_entry.html",
        dict(title="Course settings", form=form, revision=instance.revision, save=True),
    )


@transaction.atomic
def schedule(request, pk, item=None):
    course = get_object_or_404(courses(request), pk=pk)
    activity = get_object_or_404(course.activities, pk=item) if item else None
    data = request.POST
    form = coaching.ActivityForm(instance=activity)
    context = dict(
        title="Schedule · " + str(course), form=form, course=course, item=item
    )
    if request.method == "POST":
        raw = data.get("raw", "")
        token = data.get("token", "")
        origin = "JSON"
        if not token and "raw" not in data:
            form = coaching.ActivityForm(data, instance=activity)
            context["form"] = form
            if not form.is_valid():
                return render(request, "coaching_entry.html", context, status=400)
            raw = json.dumps(
                [
                    coaching.snapshot(form.instance)
                    | dict(weeks=form.cleaned_data["weeks"] or 1)
                ]
            )
            origin = "Manual"
        try:
            changes = coaching.preview(course, raw)
            if item and (
                len(changes) != 1
                or changes[0]["after"]["external"]
                != course.activities.get(pk=item).external
            ):
                raise ValidationError("Keep the occurrence ID and edit one event.")
            signature = [
                request.user.pk,
                course.pk,
                course.revision,
                item,
                digest(changes),
            ]
            if token:
                expected, origin = signing.loads(token, salt="schedule", max_age=900)
                if expected != signature:
                    return HttpResponse("Schedule changed. Preview again.", status=409)
                count = coaching.confirm(course, request.user, raw, changes, origin)
                messages.success(
                    request,
                    f"{count} schedule changes saved. Preview your updated study plan.",
                )
                return redirect("coaching")
            context.update(
                raw=raw,
                changes=changes,
                token=signing.dumps([signature, origin], salt="schedule"),
            )
        except signing.BadSignature:
            return HttpResponse("Preview expired. Please preview again.", status=409)
        except ValidationError as exc:
            return error(exc)
    return render(request, "coaching_entry.html", context)


@require_POST
def update(request, pk):
    a = get_object_or_404(CoachingActivity, enrollment__in=courses(request), pk=pk)
    d = request.POST
    try:
        revision = int(d.get("revision", ""))
        if "mapping" in d:
            coaching.map_topics(
                a,
                request.user,
                revision,
                json.loads(d["mapping"], object_pairs_hook=coaching.unique_fields),
            )
        else:
            result = (
                json.loads(d["result"], object_pairs_hook=coaching.unique_fields)
                if d.get("result")
                else None
            )
            coaching.report(
                a,
                request.user,
                revision,
                d.get("state"),
                int(d.get("minutes") or 0),
                d.get("outcome", ""),
                result,
            )
    except (ValueError, ValidationError, RecursionError) as exc:
        return error(exc)
    messages.success(request, "Student record saved. Preview changes in the planner.")
    return redirect("coaching")
