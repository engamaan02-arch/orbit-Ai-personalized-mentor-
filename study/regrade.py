"""Apply corrections to canonical responses, leaving delivery records untouched."""

import json
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils.timezone import localdate, now

from .content import clone, event, gate, reviewer
from .models import (
    Attempt,
    Correction,
    DiagnosticSession,
    GradeChange,
    Mistake,
    Question,
)
from .validation import digest


def affected(q):
    return Attempt.objects.filter(
        Q(effective=q) | Q(question=q, effective=None), invalid=False
    ).order_by("pk")


def preview(q, key):
    rows = list(
        affected(q).values(
            "pk",
            "revision",
            "answer",
            "correct",
            "submitted",
            "option_order",
            "target_id",
            "due",
            "independent",
        )
    )
    for row in rows:
        row["new"] = (
            None if key is None or row["answer"] is None else key == row["answer"]
        )
    return rows, digest(
        json.dumps([q.pk, q.version, q.key, q.state, key, rows], default=str)
    )


def snapshot(a):
    return dict(
        correct=a.correct,
        independent=a.independent,
        due=str(a.due) if a.due else None,
        invalid=a.invalid,
        effective=a.effective_id,
        issues=list(
            Mistake.objects.filter(Q(origin=a) | Q(pk=a.target_id)).values(
                "id", "status", "recurrence_of_id"
            )
        ),
    )


def reconcile(a):
    issue = Mistake.objects.filter(origin=a).first()
    active_parent = a.target if a.target_id and a.target.status != "Withdrawn" else None
    if a.correct is False:
        if hasattr(a, "diagnostic_item"):
            from .diagnostics import open_issue

            active_parent = open_issue(a)
            if issue:
                issue.recurrence_of = active_parent
        if not issue:
            Mistake.objects.create(
                origin=a,
                recurrence_of=active_parent,
                status="Linked miss" if active_parent else "Correction assigned",
            )
        else:
            issue.status = (
                "Linked miss" if issue.recurrence_of_id else "Correction assigned"
            )
            issue.save(update_fields=["status", "recurrence_of"])
    elif issue:
        issue.status = "Withdrawn"
        issue.save(update_fields=["status"])
        # A subsequent genuine miss still deserves attention.
        for miss in issue.recurrences.filter(
            origin__correct=False, origin__invalid=False
        ).order_by("origin__submitted"):
            miss.recurrence_of = None
            if hasattr(miss.origin, "diagnostic_item"):
                from .diagnostics import open_issue

                miss.recurrence_of = open_issue(miss.origin)
            miss.status = "Linked miss" if miss.recurrence_of else "Correction assigned"
            miss.save(update_fields=["recurrence_of", "status"])
    if a.target_id and a.target.status != "Withdrawn":
        parent = a.target
        last = (
            parent.checks.filter(
                invalid=False,
                submitted__isnull=False,
                question__purpose__in=["Retest", "Retention"],
            )
            .exclude(question__purpose="Retention", independent=False)
            .order_by("-submitted", "-pk")
            .first()
        )
        parent.status = "Correction assigned"
        if last and last.question.purpose == "Retention":
            parent.status = (
                "Resolved" if last.correct and last.independent else "Reopened"
            )
        elif last and last.correct and last.independent:
            parent.status = "Provisionally resolved"
        parent.save(update_fields=["status"])


@transaction.atomic
def correct(pk, user, key, reason, explanation, token, confirmed=False):
    actor = reviewer(user)
    if not confirmed or not token or not reason.strip():
        raise ValidationError("Preview, give a reason and explicitly confirm.")
    q = Question.objects.select_for_update().get(pk=pk)
    previous = Correction.objects.filter(original=q).first()
    if previous:
        if (previous.replacement.key if previous.replacement else None) == key:
            return previous
        raise ValidationError("Already corrected. Review the replacement.")
    # Lock delivered attempts before rechecking the signed preview. PostgreSQL
    # cannot lock the nullable side of the attempt-to-target outer join.
    attempts = list(
        affected(q).select_for_update(of=("self",)).select_related("question")
    )
    list(
        Mistake.objects.select_for_update()
        .filter(
            Q(pk__in=[a.target_id for a in attempts if a.target_id])
            | Q(origin_id__in=[a.pk for a in attempts])
        )
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    rows, expected = preview(q, key)
    if token != expected or any(not r["submitted"] for r in rows):
        raise ValidationError(
            "Preview changed or attempt still open. Finish it and preview again."
        )
    if key == q.key or (
        key is not None
        and (type(key) is not int or key not in range(4) or not explanation.strip())
    ):
        raise ValidationError(
            "Choose a different valid key and supply the corrected explanation."
        )
    if not rows or q.state not in ("Approved", "Disputed", "Demo", "Archived"):
        raise ValidationError("Select a delivered version.")
    from . import mastery

    old_states = {a.pk: mastery.snapshot(a) for a in attempts}
    replacement = None
    if key is not None:
        if not q.demo:
            gate(q, correction=True)
        replacement = clone(q, key=key, explanation=explanation, short="")
        state = (
            "Archived"
            if q.state == "Archived"
            or Question.objects.filter(code=q.code, state__in=["Approved", "Demo"])
            .exclude(pk=q.pk)
            .exists()
            else ("Demo" if q.demo else "Approved")
        )
        Question.objects.filter(pk=replacement.pk).update(
            state=state, reviewer=actor, reviewed_at=now(), notes=reason
        )
        replacement.refresh_from_db()
        event(replacement, user, "Corrected version", reason, previous=q.pk)
    op = Correction.objects.create(
        original=q, replacement=replacement, reason=reason, actor=actor
    )
    Question.objects.filter(pk=q.pk).update(state="Archived", updated=now())
    event(
        q, user, "Correction" if replacement else "Invalidated", reason, operation=op.pk
    )
    for a in attempts:
        before = snapshot(a)
        a.invalid = key is None
        a.effective = replacement
        a.correct = None if a.invalid or a.answer is None else a.answer == key
        a.independent = not a.invalid and a.independent
        interval = (
            a.diagnostic_item.session.config["review_days"]
            if hasattr(a, "diagnostic_item")
            else settings.REVIEW_DAYS
        )
        days = interval * (2 if a.question.purpose == "Retention" else 1)
        a.due = (
            localdate(a.submitted) + timedelta(days=days)
            if a.correct and a.independent
            else None
        )
        a.save(update_fields=["invalid", "effective", "correct", "independent", "due"])
        if before["correct"] != a.correct or a.invalid:
            reconcile(a)
        mastery.log(a, f"correction-{op.pk}", old_states[a.pk])
        GradeChange.objects.create(
            operation=op, attempt=a, before=before, after=snapshot(a)
        )
    DiagnosticSession.objects.filter(
        ended__isnull=False, items__attempt_id__in=[r["pk"] for r in rows]
    ).update(outdated=True)
    return op
