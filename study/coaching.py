"""Local coaching records. No provider network access or academic writes."""

import json
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils import timezone

from .locking import lock_student
from .models import CoachingActivity as Activity
from .models import CoachingLog, Enrollment


def safe_link(link):
    if link:
        URLValidator(schemes=["https"])(link)
        parts = urlsplit(link)
        if parts.username is not None or parts.query or parts.fragment or "\\" in link:
            raise ValidationError(
                "Use a public HTTPS reference without credentials, query or fragment."
            )
    return link


class CourseForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        exclude = ["user", "workspace", "revision"]
        widgets = {
            k: forms.DateInput(attrs={"type": "date"}) for k in ("starts", "ends")
        }

    def clean_reference(self):
        return safe_link(self.cleaned_data["reference"])

    def clean(self):
        d = super().clean()
        if d.get("starts") and d.get("ends") and d["starts"] > d["ends"]:
            raise ValidationError("Course end precedes start.")
        if not all(s.strip() for s in d.get("subjects", "").split(",")):
            raise ValidationError("Enter subject names separated by commas.")
        return d


FIELDS = (
    "external",
    "title",
    "subject",
    "kind",
    "start",
    "end",
    "minutes",
    "chapter",
    "reference",
    "cancelled",
)


class ActivityForm(forms.ModelForm):
    weeks = forms.IntegerField(
        min_value=1,
        max_value=12,
        initial=1,
        required=False,
        help_text="Weekly occurrences, including this one",
    )

    class Meta:
        model = Activity
        fields = FIELDS
        widgets = {
            k: forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}
            )
            for k in ("start", "end")
        }
        help_texts = {
            "external": "Stable identifier within this course",
            "end": "End time or homework deadline",
            "minutes": "Estimated effort including any catch-up",
        }

    def clean_reference(self):
        return safe_link(self.cleaned_data["reference"])

    def clean(self):
        d = super().clean()
        a, b = d.get("start"), d.get("end")
        if (
            a
            and b
            and (
                b <= a
                or b - a > timedelta(days=366 if d.get("kind") == "Homework" else 1)
            )
        ):
            raise ValidationError(
                "End must follow start within 24 hours, or 366 days for homework."
            )
        if not 1 <= (d.get("minutes") or 0) <= 1440:
            raise ValidationError("Enter 1–1440 study minutes.")
        return d


def snapshot(a):
    return {
        k: getattr(a, k).astimezone(UTC).isoformat()
        if k in ("start", "end")
        else getattr(a, k)
        for k in FIELDS
    }


def log(course, user, action, details):
    CoachingLog.objects.create(
        enrollment=course, actor=user, action=action, details=details
    )


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValidationError("Duplicate JSON field.")
    return dict(pairs)


def parse(raw, course):
    if len(raw) > 100000:
        raise ValidationError("Limit schedule JSON to 100000 characters.")
    try:
        rows = json.loads(raw, object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        raise ValidationError("Enter a valid JSON array.") from None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValidationError("Supply 1–100 activities.")
    expanded = {}
    for number, row in enumerate(rows, 1):
        prefix = f"Row {number}. "
        if not isinstance(row, dict) or set(row) - set(FIELDS) - {"weeks"}:
            raise ValidationError(prefix + "Unknown fields. Use the schedule template.")
        if (
            type(row.get("cancelled", False)) is not bool
            or any(type(row.get(k, 1)) is not int for k in ("minutes", "weeks"))
            or any(
                not isinstance(v, str)
                for k, v in row.items()
                if k not in ("minutes", "weeks", "cancelled")
            )
        ):
            raise ValidationError(
                prefix
                + "Use integers for minutes and weeks, boolean cancelled and text for other fields."
            )
        try:
            for k in ("start", "end"):
                dt = datetime.fromisoformat(row[k])
                if timezone.is_naive(dt) or dt.second or dt.microsecond:
                    raise ValueError
                row[k] = dt.astimezone(UTC)
        except (KeyError, ValueError, OverflowError):
            raise ValidationError(
                prefix + "Use ISO start and end with minute precision and UTC offset."
            ) from None
        form = ActivityForm(row)
        if not form.is_valid():
            raise ValidationError(prefix + form.errors.as_text())
        a = form.instance
        subjects = {s.strip() for s in a.subject.split(",")}
        if (
            not subjects
            or "" in subjects
            or subjects - {s.strip() for s in course.subjects.split(",")}
        ):
            raise ValidationError(prefix + "Choose enrolled subjects.")
        weeks = form.cleaned_data["weeks"] or 1
        external = a.external
        for i in range(weeks):
            a.external = external if i == 0 else f"{external}-w{i + 1}"
            if len(expanded) >= 240 or len(a.external) > 90 or a.external in expanded:
                raise ValidationError(
                    prefix + "Duplicate or long ID, or over 240 occurrences."
                )
            if not 1901 <= a.start.year <= 9900 or not 1901 <= a.end.year <= 9900:
                raise ValidationError(prefix + "Date outside supported range.")
            if (
                course.starts
                and timezone.localdate(a.start) < course.starts
                or course.ends
                and timezone.localdate(a.end - timedelta(microseconds=1)) > course.ends
            ):
                raise ValidationError(prefix + "Outside course dates.")
            expanded[a.external] = snapshot(a)
            a.start += timedelta(weeks=1)
            a.end += timedelta(weeks=1)
    return expanded


def records(user, mode):
    return (
        Activity.objects.filter(
            enrollment__user=user, enrollment__workspace=mode, enrollment__active=True
        )
        .select_related("enrollment")
        .order_by("start", "pk")
    )


def preview(course, raw):
    proposed = parse(raw, course)
    current = {a.external: a for a in course.activities.all()}
    busy = []
    other = records(course.user, course.workspace).exclude(enrollment=course)
    for a in [*other, *current.values()]:
        if (
            not a.cancelled
            and a.kind != "Homework"
            and (a.enrollment_id != course.pk or a.external not in proposed)
        ):
            busy.append((a.start, a.end, a.title))
    changes = []
    for key, data in proposed.items():
        a = current.get(key)
        before = snapshot(a) if a else None
        status = "Create" if not a else "Unchanged" if before == data else "Update"
        conflicts = []
        if data["kind"] != "Homework" and not data["cancelled"]:
            start, end = (datetime.fromisoformat(data[k]) for k in ("start", "end"))
            conflicts = [title for x, y, title in busy if x < end and start < y]
            busy.append((start, end, data["title"]))
        changes.append(
            dict(
                status=status,
                revision=a.revision if a else 0,
                before=before,
                after=data,
                conflicts=conflicts,
            )
        )
    return changes


@transaction.atomic
def confirm(course, user, raw, expected, origin="JSON"):
    lock_student(user)
    course = Enrollment.objects.select_for_update().get(
        pk=course.pk, user=user, workspace=course.workspace
    )
    changes = preview(course, raw)
    if changes != expected:
        raise ValidationError("Schedule changed. Preview again.")
    old = {
        a.external: a
        for a in course.activities.filter(
            external__in=[c["after"]["external"] for c in changes]
        )
    }
    create = []
    update = []
    for c in changes:
        if c["status"] == "Unchanged":
            continue
        data = c["after"]
        a = old.get(data["external"])
        if a:
            if a.result and data["subject"] != a.subject:
                raise ValidationError(
                    "Correct the test result before changing its subjects."
                )
            if a.progress != "Scheduled" and (
                data["kind"] != a.kind or data["minutes"] < a.done
            ):
                raise ValidationError(
                    "Keep the original type and completed effort or use a new ID."
                )
            if any(
                data[k] != c["before"][k]
                for k in ("title", "subject", "chapter", "kind")
            ):
                a.reviewed = False
            if a.progress == "Missed" and data["start"] != c["before"]["start"]:
                log(
                    course,
                    user,
                    "Rescheduled missed event",
                    dict(id=a.external, before=a.progress, after="Scheduled"),
                )
                a.progress = "Scheduled"
                a.caught_up = False
                a.cycle += 1
            a.revision += 1
            update.append(a)
        else:
            a = Activity(enrollment=course)
            create.append(a)
        a.origin = origin
        for k, v in data.items():
            setattr(a, k, datetime.fromisoformat(v) if k in ("start", "end") else v)
    Activity.objects.bulk_create(create)
    Activity.objects.bulk_update(
        update,
        [*FIELDS, "revision", "origin", "reviewed", "cycle", "caught_up", "progress"],
    )
    log(course, user, origin, changes)
    return len(create) + len(update)


TERMINAL = {"Attended", "Completed", "Waived"}


def change(a, actor, action, **values):
    before = {k: getattr(a, k) for k in values}
    if before == values:
        return
    for k, v in values.items():
        setattr(a, k, v)
    a.revision += 1
    a.save(update_fields=[*values, "revision"])
    log(
        a.enrollment,
        actor,
        action,
        dict(id=a.external, revision=a.revision, before=before, after=values),
    )


@transaction.atomic
def map_topics(a, user, revision, mapping, review=False):
    from .mastery import catalog

    a = Activity.objects.select_for_update().select_related("enrollment").get(pk=a.pk)
    if review:
        if (
            not user.is_staff
            or not user.has_perm("study.review_coaching_mapping")
            or a.enrollment.user_id == user.pk
        ):
            raise PermissionDenied
    elif user.pk != a.enrollment.user_id:
        raise PermissionDenied
    version, valid = catalog(a.enrollment.workspace)
    if (
        revision != a.revision
        or not isinstance(mapping, dict)
        or len(mapping) > 30
        or any(type(v) is not int or not 1 <= v <= 100 for v in mapping.values())
    ):
        raise ValidationError(
            "Check revision and use up to 30 concept IDs with coverage from 1 to 100."
        )
    if review and (
        not mapping
        or mapping != a.mapping
        or set(mapping) - set(valid)
        or a.enrollment.workspace != "Reviewed"
        or not version
        or str(version.pk) != a.syllabus
        or any(
            valid[k]["subject"] not in {v.strip() for v in a.subject.split(",")}
            for k in mapping
        )
    ):
        raise ValidationError(
            "Review requires current reviewed academic placements and an unchanged proposal."
        )
    from .models import Concept

    if Concept.objects.filter(pk__in=mapping).count() != len(mapping):
        raise ValidationError("Unknown concept ID.")
    if a.enrollment.workspace == "Demo" and set(mapping) - set(valid):
        raise ValidationError("Use Demo concepts only.")
    change(
        a,
        user,
        "Mapping review" if review else "Proposed mapping",
        mapping=mapping,
        reviewed=review,
        syllabus=str(version.pk) if version else "",
    )


def scores(result, subjects):
    if not isinstance(result, dict) or set(result) - {
        "obtained",
        "maximum",
        "subjects",
        "topics",
    }:
        raise ValidationError("Use obtained, maximum and optional subjects and topics.")

    def valid(x):
        return (
            isinstance(x, dict)
            and all(type(x.get(k)) is int for k in ("obtained", "maximum"))
            and 0 < x["maximum"] <= 100000
            and 0 <= x["obtained"] <= x["maximum"]
        )

    parts = result.get("subjects", {})
    topics = result.get("topics", {})
    if (
        not valid(result)
        or not isinstance(parts, dict)
        or not isinstance(topics, dict)
        or len(topics) > 50
        or any(not isinstance(v, str) or len(v) > 120 for v in topics.values())
    ):
        raise ValidationError(
            "Use nonnegative whole marks up to the positive maximum and short topic notes."
        )
    if parts and (
        set(parts) != subjects
        or any(not valid(x) or len(x) != 2 for x in parts.values())
        or any(
            sum(x[k] for x in parts.values()) != result[k]
            for k in ("obtained", "maximum")
        )
    ):
        raise ValidationError(
            "Subject marks and maxima must cover the test subjects and sum to totals."
        )


@transaction.atomic
def report(a, user, revision, state, minutes=0, outcome="", result=None):
    lock_student(user)
    a = (
        Activity.objects.select_for_update()
        .select_related("enrollment")
        .get(pk=a.pk, enrollment__user=user)
    )
    if revision != a.revision or a.cancelled or not a.enrollment.active:
        raise ValidationError("Activity changed or unavailable. Reload.")
    if (
        state not in TERMINAL | {"In progress", "Partial", "Missed", "Not started"}
        or not 0 <= minutes <= a.minutes
        or len(outcome) > 300
    ):
        raise ValidationError("Check progress state, minutes and outcome.")
    if state == "Missed" and timezone.now() < a.end:
        raise ValidationError("Report a missed activity after it ends.")
    if state == "Waived" and not outcome.strip():
        raise ValidationError("Record why you are waiving this work.")
    if state == "Attended" and a.kind == "Homework":
        raise ValidationError("Use Completed for homework.")
    if (
        state in {"Not started", "Missed"}
        and minutes
        or state in {"Partial", "In progress"}
        and minutes >= a.minutes
    ):
        raise ValidationError("Check partial progress against estimated minutes.")
    values = dict(
        progress=state,
        caught_up=state == "Missed"
        or (a.caught_up and state not in {"Attended", "Not started"}),
        cycle=a.cycle + int(state not in TERMINAL and minutes < a.done),
        done=a.minutes if state in TERMINAL else minutes,
        outcome=outcome,
    )
    if state not in {"Attended", "Completed"} and a.result:
        values["result"] = {}
    if result is not None:
        if a.kind != "Test" or state not in {"Attended", "Completed"}:
            raise ValidationError("Scores require a completed coaching test.")
        scores(result, {s.strip() for s in a.subject.split(",")})
        values["result"] = result | {"source": "Student report", "verified": False}
    change(a, user, "Student report", **values)
