"""Evidence replay from canonical attempts. No persisted mastery score."""

from collections import Counter, defaultdict, deque
from datetime import UTC, timedelta

from django.utils import timezone

from .content import inventory
from .diagnostics import scope
from .models import (
    Concept,
    LearningEvent,
    MasteryPolicy,
    SyllabusVersion,
)


def policy():
    return MasteryPolicy.objects.order_by("-pk").first() or MasteryPolicy(
        version="evidence-v1"
    )


def next_due(at, days, p):
    due = at + timedelta(days=days)
    minimum = at + timedelta(days=p.rules["minimum_delay"])
    if p.horizon and p.horizon > at:
        due = max(minimum, min(due, p.horizon))
    return due


class SuccessWindow:
    """Recent consecutive successes. Each family enters and leaves once."""

    def __init__(self, rules):
        self.rules = rules
        self.rows = deque()
        self.skills = Counter()
        self.levels = Counter()
        self.points = 0

    def count(self, e, sign):
        self.points += sign * (
            self.rules["unsure_weight"] if e["confidence"] == "Unsure" else 2
        )
        for counts, key, unknown in (
            (self.skills, "skill", "Unclassified"),
            (self.levels, "difficulty", "Unknown"),
        ):
            value = e[key]
            if value and value != unknown:
                counts[value] += sign
                if not counts[value]:
                    del counts[value]

    def expire(self, at):
        cutoff = at - timedelta(days=self.rules["recent_days"])
        while self.rows and self.rows[0]["at"] < cutoff:
            self.count(self.rows.popleft(), -1)

    def add(self, e):
        self.expire(e["at"])
        self.rows.append(e)
        self.count(e, 1)

    def sufficient(self):
        return (
            self.points >= 2 * self.rules["successes"]
            and (self.rules["skills"] == 1 or len(self.skills) >= self.rules["skills"])
            and (
                self.rules["difficulties"] == 1
                or len(self.levels) >= self.rules["difficulties"]
            )
        )


def replay(events, p, at):
    """Ordered, already gated evidence for one owner, workspace and concept."""
    if timezone.is_naive(at):
        raise ValueError("Use an aware clock")
    at = at.astimezone(UTC)
    rules = p.rules
    intervals = rules["intervals"]
    level = passed = failed = misses = 0
    seen = set()
    window = SuccessWindow(rules)
    direct = []
    reviews = []
    prior = success = failure = due = correction = retest = delayed = None
    verified = False
    established = False
    for e in sorted(
        events, key=lambda row: (row["at"].astimezone(UTC), row["attempt"])
    ):
        t = e["at"].astimezone(UTC)
        if t > at or e["family"] in seen:
            continue
        seen.add(e["family"])
        if e["correction"]:
            correction = e["started"]
        e["gap_seconds"] = (
            (e["started"].astimezone(UTC) - prior).total_seconds() if prior else None
        )
        qualifies = bool(
            e["purpose"] == "Retention"
            and success
            and prior
            and e["gap_seconds"] >= 86400 * rules["minimum_delay"]
        )
        prior = t
        e["delayed"] = False
        if not e["independent"]:
            if due:
                due = max(due, t + timedelta(days=rules["minimum_delay"]))
            continue
        direct.append(e)
        if e["purpose"] == "Retest":
            retest = t
        ok = e["correct"]
        if ok:
            success = t
            misses = 0
            window.add(e | {"at": t})
            established = established or window.sufficient()
        else:
            failure = t
            window = SuccessWindow(rules)
            misses += 1
            verified = False
        if qualifies:
            e["delayed"] = True
            delayed = t
            if ok:
                passed += 1
                verified = True
                if window.sufficient() and e["confidence"] != "Unsure":
                    level = min(level + 1, len(intervals) - 1)
            else:
                failed += 1
                level = max(0, level - 1)
            reviews.append(
                dict(at=t, attempt=e["attempt"], correct=ok, days=intervals[level])
            )
        elif not ok:
            level = 0
        if success:
            due = next_due(t, intervals[level], p)
    cutoff = at - timedelta(days=rules["recent_days"])
    window.expire(at)
    recent = window.rows
    skills = window.skills
    levels = window.levels
    enough = window.sufficient()
    reopened = established and misses >= rules["reopen"]
    conflict = bool(
        success and failure and (misses or not enough) and failure >= cutoff
    )
    if not direct:
        state = "Insufficient evidence" if prior else "Unassessed"
    elif reopened:
        state = "Weakness reopened"
    elif conflict:
        state = "Conflicting evidence"
    elif enough:
        state = "Independently demonstrated"
    elif success and not misses:
        state = "Developing"
    else:
        state = "Learning"
    retained = verified and enough and delayed >= cutoff
    retention = (
        "Retained under policy"
        if retained
        else "Verification pending"
        if success
        else "Unassessed"
    )
    reasons = [
        f"{len(recent)} recent consecutive independent successes across distinct families. Policy requires {rules['successes']}.",
        f"{passed} delayed successes and {failed} delayed failures."
        if reviews
        else "No eligible delayed review yet.",
    ]
    if not enough and len(recent) >= rules["successes"]:
        reasons.append(
            "Check confidence weight and required skill or difficulty coverage."
        )
    if any(e["confidence"] == "Unsure" for e in recent):
        reasons.append(
            f"Unsure answers contribute {rules['unsure_weight']} of 2 evidence units each."
        )
    if reopened:
        reasons.append(
            f"{misses} consecutive independent misses after earlier success. Revisit the correction."
        )
    elif conflict:
        reasons.append("Mixed results need a fresh independent check.")
    if due and due <= at:
        reasons.append(
            "Revision due under this schedule. Elapsed time alone does not prove forgetting."
        )
    if success and success < cutoff:
        reasons.append("Earlier success is outside the recent evidence window.")
    return dict(
        state=state,
        sufficient=enough,
        retention=retention,
        retained=retained,
        independent=len(direct),
        correct=sum(bool(e["correct"]) for e in direct),
        families=len(direct),
        skills=sorted(skills),
        difficulties=sorted(levels),
        misses=misses,
        last_success=success,
        last_failure=failure,
        last_activity=prior,
        last_correction=correction,
        last_retest=retest,
        last_delayed=delayed,
        passed=passed,
        failed=failed,
        interval=intervals[level] if due else None,
        due=due,
        overdue=max(0, (at - due).days) if due else 0,
        ready=bool(due and at >= due),
        reopened=reopened,
        conflict=conflict,
        reasons=reasons,
        reviews=reviews,
        policy=p.version,
        supporting=[e["attempt"] for e in direct[-12:]],
        evidence_units=window.points,
        corrective="Correction needed" if misses else "Monitor" if failure else "None",
    )


def catalog(mode, version=None):
    if mode == "Demo":
        return None, scope(mode, None)
    if mode == "Preview":
        from .preview import preview_concept_scope

        version = (
            version
            or SyllabusVersion.objects.filter(state__in=["Official", "Provisional", "Draft"])
            .order_by("-year", "-created")
            .first()
        )
        return version, preview_concept_scope(version)
    version = (
        version
        or SyllabusVersion.objects.filter(state__in=["Official", "Provisional"])
        .order_by("-year", "-created")
        .first()
    )
    return version, scope("Reviewed", version)


def eligible(mode, version, ids, user=None):
    qs = inventory(mode, user).filter(concept_id__in=ids)
    if mode == "Preview":
        return qs
    if mode != "Demo":
        if not version:
            return qs.none()
        qs = qs.filter(syllabus=version.pk).exclude(authoring="Demo")
    return qs


def evidence(a):
    q = a.current
    item = getattr(a, "diagnostic_item", None)
    origin = ("Baseline" if item.stage == 1 else "Adaptive") if item else q.purpose
    if (
        not item
        and q.purpose in ("Practice", "Sectional")
        and q.topic in ("Chapter", "Mixed")
    ):
        origin = q.topic
    return dict(
        at=a.submitted,
        started=a.started,
        attempt=a.pk,
        family=a.family,
        question=a.question_id,
        version=a.question.version,
        effective=q.pk,
        mapping=q.syllabus,
        concept=q.concept_id,
        workspace=a.workspace,
        academically_eligible=a.workspace not in ("Demo", "Preview"),
        context=a.learning_context,
        purpose=q.purpose,
        origin=origin,
        correct=a.correct,
        confidence=a.confidence,
        independent=a.independent
        and a.correct is not None
        and q.purpose != "Guided"
        and a.confidence not in ("Guess", "I don't know"),
        assisted=q.purpose == "Guided",
        hints=0,
        skill=q.skill,
        difficulty=q.difficulty,
        correction=a.learning_context.get("correction", False),
        previous_family_exposure=False,
        effective_version=q.version,
    )


def states(
    user,
    mode,
    *,
    at=None,
    code=None,
    version=None,
    items=None,
    include_open=False,
    omit=None,
    p=None,
    mapping=None,
):
    at = at or timezone.now()
    p = p or policy()
    if mapping is None:
        version, mapping = catalog(mode, version)
    if items is None:
        items = (
            Concept.objects.filter(pk__in=mapping)
            if mode == "Demo"
            else Concept.objects.all()
        )
        if code:
            items = items.filter(pk=code)
        items = {c.pk: c for c in items}
    ids = set(items).intersection(mapping)
    valid = eligible(mode, version, ids).values("pk")
    from django.db.models import F
    from django.db.models.functions import Coalesce

    rows = (
        user.attempt_set.filter(
            workspace=mode,
            submitted__lte=at,
            invalid=False,
            question__concept_id__in=ids,
        )
        .annotate(applied=Coalesce("effective_id", "question_id"))
        .filter(applied__in=valid, family=F("question__family"))
    )
    if not include_open:
        rows = rows.exclude(
            diagnostic_item__isnull=False, diagnostic_item__session__ended=None
        )
    if omit:
        rows = rows.exclude(pk=omit)
    grouped = defaultdict(list)
    for a in rows.select_related("question", "effective", "diagnostic_item").order_by(
        "submitted", "pk"
    ):
        grouped[a.question.concept_id].append(evidence(a))
    return {
        k: replay(grouped[k], p, at)
        | dict(
            code=k,
            name=c.name,
            events=grouped[k],
            mapped=k in ids,
            syllabus=version.pk if version else "demo-v1" if mode == "Demo" else None,
        )
        for k, c in items.items()
    }


def snapshot(a, *, omit=None):
    code = a.question.concept_id
    s = states(
        a.user,
        a.workspace,
        items={code: a.question.concept},
        include_open=True,
        omit=omit,
    )[code]
    return {
        k: s[k]
        for k in (
            "state",
            "policy",
            "retention",
            "reasons",
            "supporting",
            "interval",
            "corrective",
            "correct",
            "independent",
            "passed",
            "failed",
            "reopened",
            "sufficient",
            "retained",
        )
    } | {"due": s["due"].isoformat() if s["due"] else None}


def log(a, event="submission", before=None):
    after = snapshot(a)
    if (
        event == "submission"
        and a.due
        and after["due"]
        and not hasattr(a, "diagnostic_item")
    ):
        from datetime import datetime

        a.due = timezone.localdate(datetime.fromisoformat(after["due"]))
        a.save(update_fields=["due"])
    LearningEvent.objects.get_or_create(
        attempt=a,
        event=event,
        defaults=dict(
            policy=after["policy"],
            before=before if before is not None else snapshot(a, omit=a.pk),
            after=after,
        ),
    )
