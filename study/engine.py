from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.utils.timezone import localdate, now

from .models import Concept, Mistake, Question


def queue(user):
    """One row per actionable issue, otherwise one per demo concept."""
    history = defaultdict(list)
    checks = {}
    for a in (
        user.attempt_set.filter(submitted__isnull=False, question__state="Demo")
        .select_related("question")
        .order_by("-submitted", "-pk")
    ):
        if a.question.purpose == "Guided":
            continue
        history[a.question.concept_id].append(a)
        if a.target_id:
            checks.setdefault(a.target_id, a)
    issues = defaultdict(list)
    for issue in (
        Mistake.objects.filter(
            origin__user=user, origin__question__state="Demo", recurrence_of=None
        )
        .select_related("origin__question", "retest__question")
        .order_by("-pk")
    ):
        if issue.status != "Resolved" or issue.pk in checks:
            issues[issue.origin.question.concept_id].append(issue)
    fresh = {}
    for q in (
        Question.objects.filter(state="Demo")
        .exclude(family__in=user.attempt_set.values("family"))
        .order_by("pk")
    ):
        fresh.setdefault((q.concept_id, q.purpose), q)
    rows = []
    for concept in Concept.objects.filter(version="demo-v1").order_by("-subject", "pk"):
        items = history[concept.pk]
        independent = [a for a in items if a.independent]
        for issue in issues[concept.pk] or [None]:
            last = items[0] if items else None
            if issue:
                last = checks.get(issue.pk, issue.origin)
                # Only trust a pre-migration link when its scope matches.
                old = issue.retest
                if (
                    issue.pk not in checks
                    and issue.status == "Provisionally resolved"
                    and old
                    and old.user_id == user.pk
                    and old.question.concept_id == concept.pk
                    and old.question.state == "Demo"
                    and old.independent
                    and old.correct
                ):
                    last = old
            due = last.due if last else None
            status, mode, reason, priority = (
                "Not assessed",
                "Diagnostic",
                "Start with one question to see what you remember.",
                3,
            )
            if due:
                if due <= localdate():
                    status, mode, reason, priority = (
                        "Retention check due",
                        "Retention",
                        "Check what you remember after a break.",
                        0,
                    )
                else:
                    status = (
                        "Improving"
                        if last.question.purpose == "Retest"
                        else "Developing"
                    )
                    if last.question.purpose == "Retention":
                        status = "Delayed check passed"
                    mode = None
                    priority = 5
            elif last and not issue:
                status = "Needs investigation"
                reason = "Try a fresh diagnostic to check uncertain evidence."
                priority = 2
            elif last:
                mode = "Retest"
                priority = (
                    1
                    if last.confidence == "Fully confident" and last.correct is False
                    else 2
                )
                status = (
                    "Needs practice" if last.correct is False else "Needs investigation"
                )
                reason = concept.task
            guided = fresh.get((concept.pk, "Guided")) if mode == "Retest" else None
            rows.append(
                dict(
                    guided=guided,
                    concept=concept,
                    issue=issue,
                    status=status,
                    mode=mode,
                    reason=reason,
                    priority=priority,
                    question=fresh.get((concept.pk, mode)),
                    due=due,
                    last=last,
                    count=len(independent),
                    right=sum(a.correct for a in independent),
                    minutes=5 if mode == "Retest" else 2,
                )
            )
    return sorted(rows, key=lambda r: r["priority"])


def grade(a):
    """Called within the locked submission transaction. Attempts retain each outcome."""
    if a.submitted:
        return
    a.submitted = now()
    a.correct = None if a.answer is None else a.answer == a.question.key
    a.independent = (
        a.answer is not None
        and a.confidence not in ("Guess", "I don't know")
        and a.question.purpose != "Guided"
    )
    passed = a.correct and a.independent
    if passed:
        days = settings.REVIEW_DAYS * (2 if a.question.purpose == "Retention" else 1)
        a.due = localdate() + timedelta(days=days)
    a.save()
    issue = a.target
    if issue:
        if a.question.purpose == "Retest":
            issue.status = "Provisionally resolved" if passed else "Correction assigned"
        elif a.question.purpose == "Retention":
            issue.status = "Resolved" if passed else "Reopened"
        issue.save(update_fields=["status"])
    if a.correct is False:
        Mistake.objects.create(
            origin=a,
            recurrence_of=issue,
            status="Linked miss" if issue else "Correction assigned",
        )
