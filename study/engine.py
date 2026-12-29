from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.utils.timezone import localdate, now

from .content import first_items
from .models import Concept, DiagnosticItem, Mistake


def queue(user, workspace="Demo"):
    """One row per actionable issue, otherwise one per concept."""
    history = defaultdict(list)
    checks = {}
    for a in (
        user.attempt_set.filter(
            submitted__isnull=False, workspace=workspace, invalid=False
        )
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
            origin__user=user,
            origin__workspace=workspace,
            origin__invalid=False,
            recurrence_of=None,
        )
        .exclude(status="Withdrawn")
        .select_related("origin__question", "retest__question")
        .order_by("-pk")
    ):
        if issue.status != "Resolved" or issue.pk in checks:
            issues[issue.origin.question.concept_id].append(issue)
    fresh = first_items(user, workspace)
    rows = []
    reserved = DiagnosticItem.objects.filter(session__user=user, session__ended=None)
    concepts = Concept.objects.exclude(
        pk__in=reserved.values("attempt__question__concept_id")
    )
    if workspace == "Demo":
        from django.db.models import Q

        concepts = concepts.filter(
            Q(version="demo-v1") | Q(pk__in=set(history) | {code for code, _ in fresh})
        )
    else:
        concepts = concepts.filter(pk__in=set(history) | {code for code, _ in fresh})
    for concept in concepts.order_by("-subject", "pk"):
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
                    and old.workspace == workspace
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
            if workspace == "Independent":
                mode = next(
                    (
                        purpose
                        for purpose in ("Sectional", "Mock", "Simulation")
                        if (concept.pk, purpose) in fresh
                    ),
                    "Sectional",
                )
                reason = "Reserved independent item. Starting consumes this family. This is a single check, not an exam score."
            elif (
                workspace in ("Reviewed", "Demo", "Preview")
                and not issue
                and mode == "Diagnostic"
                and (concept.pk, mode) not in fresh
                and (
                    (concept.pk, "Practice") in fresh
                    or (concept.pk, "Sectional") in fresh
                )
            ):
                mode = "Practice" if (concept.pk, "Practice") in fresh else "Sectional"
                reason = "Use a fresh practice question."
            selected_q = fresh.get((concept.pk, mode))
            if (
                workspace == "Preview"
                and mode in ("Retest", "Retention")
                and selected_q is None
            ):
                # Fall back strictly to an unseen independent non-Guided family (never a seen/assisted item!)
                # Keeps row["mode"] faithful as Retest/Retention while avoiding false dead ends.
                alt = next(
                    (
                        cand
                        for cand in ("Practice", "Retest", "Diagnostic", "Retention")
                        if cand != mode and (concept.pk, cand) in fresh
                    ),
                    None,
                )
                if alt:
                    selected_q = fresh[(concept.pk, alt)]
                    reason = f"Exact {mode.lower()} bucket exhausted; using a fresh unseen {alt.lower()} family."
            if (
                workspace in ("Reviewed", "Demo", "Preview")
                and not issue
                and not mode
                and (concept.pk, "Practice") in fresh
            ):
                mode = "Practice"
                selected_q = fresh.get((concept.pk, mode))
                reason = "Optional independent practice before the scheduled check."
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
                    question=selected_q,
                    due=due,
                    last=last,
                    count=len(independent),
                    right=sum(a.correct for a in independent),
                    minutes=5 if mode == "Retest" else 2,
                )
            )
    return sorted(rows, key=lambda r: r["priority"])


def grade(a, *, merge=None, review_days=None):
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
        days = (settings.REVIEW_DAYS if review_days is None else review_days) * (
            2 if a.question.purpose == "Retention" else 1
        )
        a.due = localdate() + timedelta(days=days)
    a.save()
    issue = a.target
    if issue and issue.status == "Withdrawn":
        issue = None
    if issue:
        if a.question.purpose == "Retest":
            issue.status = "Provisionally resolved" if passed else "Correction assigned"
        elif a.question.purpose == "Retention" and a.independent:
            issue.status = "Resolved" if passed else "Reopened"
        issue.save(update_fields=["status"])
    if a.correct is False:
        if not issue and not merge and a.learning_context.get("revision"):
            from .diagnostics import open_issue

            merge = open_issue(a)
        issue = issue or merge
        Mistake.objects.create(
            origin=a,
            recurrence_of=issue,
            status="Linked miss" if issue else "Correction assigned",
        )
    from .mastery import log

    log(a)
