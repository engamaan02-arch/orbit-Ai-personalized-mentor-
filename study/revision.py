"""A ranked read model. Recheck under the start transaction before delivery."""

from django.utils import timezone

from .mastery import catalog, eligible, policy, states
from .models import DiagnosticItem, Mistake


def rank(s, p, at, foundation=False):
    signals = {}
    if s["ready"]:
        signals["due"] = 1
        if s["overdue"]:
            signals["overdue"] = min(30, s["overdue"])
    if s["conflict"]:
        signals["conflict"] = 1
    if s["failed"]:
        signals["failure"] = min(3, s["failed"])
    if not s["retained"]:
        signals["pending"] = 1
    if s["misses"]:
        signals["corrective"] = 1
    if foundation:
        signals["foundation"] = 1
    if (
        p.horizon
        and 0 < (p.horizon - at).total_seconds() <= 86400 * p.rules["exam_window"]
    ):
        signals["exam"] = 1
    return sum(p.rules["weights"][k] * n for k, n in signals.items()), list(signals)


def plan(user, mode, *, at=None, code=None):
    at = at or timezone.now()
    p = policy()
    from .diagnostics import policy as diagnostic_policy

    gated = mode not in ("Demo", "Preview") and not diagnostic_policy()["ready"]
    version, mapping = catalog(mode)
    data = states(user, mode, version=version, at=at, code=code, p=p, mapping=mapping)
    valid = set(data).intersection(mapping)
    resources = set()
    foundations = set()
    if version:
        resources = set(
            version.nodes.filter(active=True, review="Reviewed", concept_id__in=valid)
            .exclude(resource="")
            .values_list("concept_id", flat=True)
        )
        foundations = set(
            version.edges.filter(
                kind="Required",
                review="Reviewed",
                source_id__in=valid,
                target_id__in=mapping,
            ).values_list("source_id", flat=True)
        )
    fresh = {}
    pool = eligible(mode, version, valid, user).filter(
        purpose__in=["Retention", "Retest", "Practice", "Diagnostic"]
    )
    seen = user.attempt_set.all()
    for field in ("code", "fingerprint", "shape"):
        pool = pool.exclude(
            **{
                field + "__in": seen.exclude(**{"question__" + field: ""}).values(
                    "question__" + field
                )
            }
        )
    for q in pool.only("concept_id", "seconds", "purpose").order_by("seconds", "pk"):
        fresh.setdefault((q.concept_id, q.purpose), q)
    issues = {}
    eligible_attempts = {
        e["attempt"] for s in data.values() for e in s["events"] if e["independent"]
    }
    for issue in (
        Mistake.objects.filter(
            origin__user=user,
            origin__workspace=mode,
            origin__invalid=False,
            recurrence_of=None,
            origin__question__concept_id__in=valid,
            status__in=["Reopened", "Correction assigned", "Provisionally resolved"],
        )
        .select_related("origin__question")
        .order_by("pk")
    ):
        k = issue.origin.question.concept_id
        if issue.origin_id in eligible_attempts and (
            k not in issues or issues[k].status == "Provisionally resolved"
        ):
            issues[k] = issue
    reserved = set(
        DiagnosticItem.objects.filter(
            session__user=user, session__ended=None
        ).values_list("attempt__question__concept_id", flat=True)
    )
    busy = user.attempt_set.filter(parked=False, submitted=None).first()
    running = user.diagnostics.filter(ended=None, state="Running").exists()
    result = dict(
        actionable=[],
        upcoming=[],
        blocked=[],
        states=data,
        active=busy.pk if busy else None,
        policy=p.version,
    )
    for k, s in data.items():
        issue = issues.get(k)
        correction = issue and issue.status != "Provisionally resolved"
        if correction:
            purpose = "Retest"
            action = "Complete correction and retest"
        elif (
            s["due"]
            and not s["ready"]
            and not s["sufficient"]
            and (k, "Practice") in fresh
        ):
            purpose = "Practice"
            action = "Collect a fresh independent response"
        elif s["due"]:
            purpose = "Retention"
            action = "Verify delayed retention"
        else:
            purpose = "Practice" if (k, "Practice") in fresh else "Diagnostic"
            action = "Collect independent evidence"
        q = fresh.get((k, purpose))
        score, codes = rank(s, p, at, k in foundations)
        blocks = []
        if gated:
            blocks.append("Reviewed pilot requires academic sign-off")
        if not s["mapped"]:
            blocks.append("Reviewed mapping required")
        if not q:
            blocks.append(f"No fresh eligible {purpose.lower()} question")
        if running or k in reserved:
            blocks.append("Reserved by an open diagnostic")
        if busy:
            blocks.append("Finish the current assessment first")
        if mode == "Independent":
            blocks.append(
                "Reserved assessments stay separate. Use Reviewed for revision."
            )
        bucket = (
            "blocked"
            if blocks
            else "upcoming"
            if purpose == "Retention" and not s["ready"]
            else "actionable"
        )
        notes = {
            "foundation": "A reviewed requirement supports another objective.",
            "exam": "The planning deadline is close.",
            "failure": "Prior delayed misses raise priority.",
            "corrective": "Review the most recent error before reassessment.",
        }
        priority_notes = [notes[c] for c in codes if c in notes]
        s.update(
            priority_notes=priority_notes,
            priority=score,
            level="High" if score >= 40 else "Normal" if score >= 15 else "Low",
            reason_codes=codes,
            explanation=" ".join(s["reasons"] + priority_notes + blocks),
            estimated_seconds=q.seconds if q else None,
            action=action,
            required=purpose,
            seconds=q.seconds if q else None,
            available=bool(q),
            resource=k in resources,
            blocks=blocks,
            bucket=bucket,
            question_id=q.pk if q else None,
            issue_id=issue.pk if issue and purpose in ("Retention", "Retest") else None,
        )
        result[bucket].append(s)
    for group in ("actionable", "upcoming", "blocked"):
        result[group].sort(
            key=lambda s: (
                s["due"] if group == "upcoming" else -s["priority"],
                s["seconds"] or 86401,
                s["code"],
            )
        )
    result["due"] = [s["code"] for s in data.values() if s["ready"]]
    result["reopened"] = [s["code"] for s in data.values() if s["reopened"]]
    result["gaps"] = [s["code"] for s in data.values() if not s["available"]]
    return result
