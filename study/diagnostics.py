"""Deterministic diagnostic selection and transitions on existing attempts."""

from collections import Counter, defaultdict
from random import SystemRandom

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.timezone import now

from .content import inventory
from .diagnostic_policy import STAGES, SUBJECTS, defaults
from .knowledge import Tree
from .locking import lock_student
from .models import (
    Attempt,
    Concept,
    DiagnosticItem,
    DiagnosticPolicy,
    DiagnosticSession,
    Mistake,
    SyllabusVersion,
)


def preparation(user):
    p = user.profile
    return dict(
        year=p.exam_year,
        target=p.target,
        language=p.language,
        minutes=p.minutes,
        confidence={s: getattr(p, s.lower() + "_confidence") for s in SUBJECTS},
        studied=p.studied,
        priorities=p.priorities,
        experience=p.background,
        resources=p.preferences,
        coaching=p.coaching,
        routine=p.routine,
        mocks=[
            dict(m, date=m["date"].isoformat())
            for m in user.mock_set.order_by("-date").values(
                "date", "score", "maximum", "physics", "chemistry", "biology"
            )[:3]
        ],
    )


def policy():
    obj = DiagnosticPolicy.objects.order_by("-pk").first()
    return dict(
        version=obj.version if obj else "pilot-1",
        ready=bool(obj and obj.academic_ready),
        rules=obj.rules if obj else defaults(),
        grading="canonical-v1 / distinct-v1",
        review_days=settings.REVIEW_DAYS,
        selector="adaptive-v1",
    )


def scope(mode, version):
    if mode == "Demo":
        return {
            c.pk: dict(name=c.name, subject=c.subject, chapter=c.chapter)
            for c in Concept.objects.filter(
                version="demo-v1", subject__in=SUBJECTS
            ).order_by("pk")
        }
    if mode == "Preview":
        from .preview import preview_concept_scope

        return preview_concept_scope(version)
    if not version or version.state not in ("Official", "Provisional"):
        return {}
    tree = Tree(version)
    result = {}
    for node in tree.nodes.values():
        if not node.concept_id:
            continue
        path = tree.ancestors(node)
        if node.subject in SUBJECTS and all(
            n.review == "Reviewed" for n in path + [node]
        ):
            result[node.concept_id] = dict(
                name=node.name,
                subject=node.subject,
                chapter=path[2].name,
                placement=node.code,
                source=node.citation,
            )
    return result


def pool(session):
    """Fresh academic rights and exposure checks on every delivery."""
    mode = session.workspace
    ids = set(session.config["scope"])
    if mode == "Preview":
        from .preview import can_use_preview

        if not can_use_preview(session.user):
            return []
    if mode == "Reviewed":
        if not session.config["ready"] or not policy()["ready"]:
            return []
        ids.intersection_update(scope(mode, session.syllabus))
    qs = inventory(
        mode, session.user, purposes=session.config["rules"]["purposes"]
    ).filter(concept_id__in=ids)
    if mode == "Reviewed":
        qs = qs.filter(syllabus=session.syllabus_id)
    seen = session.user.attempt_set.filter(workspace=mode) if mode == "Preview" else session.user.attempt_set.all()
    for field in ("code", "fingerprint", "shape"):
        qs = qs.exclude(**{field + "__in": seen.values("question__" + field)})
    return list(
        qs.only(
            "code",
            "family",
            "version",
            "concept_id",
            "purpose",
            "seconds",
            "skill",
            "difficulty",
            "shuffle_safe",
            "syllabus",
            "shape",
            "fingerprint",
        ).order_by("code", "version", "pk")
    )


def eligible_delivery(item):
    """Recheck rights and reviewed mappings even across a long pause."""
    s = item.session
    a = item.attempt
    q = a.question
    if s.workspace == "Preview":
        from .preview import can_use_preview, is_preview_practice_eligible

        return can_use_preview(s.user) and is_preview_practice_eligible(q)
    if s.workspace == "Reviewed":
        if not policy()["ready"] or q.syllabus != s.syllabus_id:
            return False
        catalog = scope(s.workspace, s.syllabus)
        if q.concept_id not in catalog:
            return False
        link = item.selection.get("dependency")
        if link and (
            link["target"] not in catalog
            or not s.syllabus.edges.filter(
                pk=link["edge"],
                kind="Required",
                review="Reviewed",
                source_id=q.concept_id,
                target_id=link["target"],
            ).exists()
        ):
            return False
    return (
        inventory(s.workspace, purposes=s.config["rules"]["purposes"])
        .filter(pk=q.pk)
        .exists()
    )


HEARTBEAT_LIMIT = 30


def elapsed(item, at=None):
    return item.seconds + (
        min(HEARTBEAT_LIMIT, max(0, ((at or now()) - item.clock).total_seconds()))
        if item.clock
        else 0
    )


def heartbeat(item):
    at = now()
    if item.clock and at > item.clock:
        item.seconds = elapsed(item, at)
        item.clock = at
        item.save(update_fields=["seconds", "clock"])


def budget(session, items):
    stage = session.stage
    rules = session.config["rules"]
    current = [i for i in items if i.stage == stage]
    left = 60 * rules["minutes"][stage - 1] - sum(elapsed(i) for i in current)
    limit = rules["questions"][stage - 1]
    return dict(
        used=len(current),
        limit=limit,
        seconds=max(0, int(left)),
        remaining=limit - len(current),
    )


def history(session):
    evidence = defaultdict(list)
    for a in (
        session.user.attempt_set.filter(
            workspace=session.workspace, submitted__isnull=False, invalid=False
        )
        .select_related("question")
        .order_by("-submitted", "-id")
    ):
        if a.question.purpose != "Guided":
            evidence[a.question.concept_id].append(a)
    return evidence


def gaps(session, items, evidence):
    """Consider one-hop foundations of actual, non-probe diagnostic targets only."""
    if session.stage != 2 or session.workspace != "Reviewed":
        return {}
    probes = [i for i in items if i.selection["probe_for"]]
    if len(probes) >= session.config["rules"]["probes"]:
        return {}
    targets = {
        i.attempt.question.concept_id
        for i in items
        if not i.selection["probe_for"] and not i.attempt.invalid
    }
    targets.difference_update(i.selection["probe_for"] for i in probes)
    targets.intersection_update(scope(session.workspace, session.syllabus))
    links = {}
    for edge in session.syllabus.edges.filter(
        kind="Required",
        review="Reviewed",
        source_id__in=session.config["scope"],
        target_id__in=targets,
    ).order_by("priority", "source_id", "target_id"):
        direct = [a for a in evidence[edge.target_id] if a.independent][:2]
        foundation = [a for a in evidence[edge.source_id] if a.independent]
        if (
            len(direct) == 2
            and all(a.correct is False for a in direct)
            and (not foundation or foundation[0].correct is False)
        ):
            links.setdefault(
                edge.source_id,
                dict(
                    target=edge.target_id,
                    evidence=[a.pk for a in direct],
                    edge=edge.pk,
                    priority=edge.priority,
                    rationale=edge.rationale,
                ),
            )
    return links


def select(session, items, candidates, seconds):
    rules = session.config["rules"]
    scope_ = session.config["scope"]
    evidence = history(session)
    probes = gaps(session, items, evidence)
    seen = [i.attempt.question for i in items if not i.attempt.invalid]
    sampled = {q.concept_id for q in seen}
    subjects = Counter(scope_[q.concept_id]["subject"] for q in seen)
    chapters = {(scope_[k]["subject"], scope_[k]["chapter"]) for k in sampled}
    skills = {q.skill for q in seen}
    difficulties = {q.difficulty for q in seen}
    stage = session.stage
    used = {i.attempt.question.concept_id for i in items if i.stage == stage}
    ranked = []
    too_long = False
    for q in candidates:
        k = q.concept_id
        meta = scope_[k]
        subject = meta["subject"]
        allocation = rules["allocation"][subject]
        if not allocation or k in used:
            continue
        past = evidence[k]
        latest = past[0] if past else None
        miss = bool(latest and latest.correct is False and latest.independent)
        uncertain = bool(
            latest
            and (
                not latest.independent
                or latest.confidence in ("Partially confident", "Unsure")
            )
        )
        probe = probes.get(k)
        if stage == 1:
            if subjects[subject] >= allocation:
                continue
        elif stage == 2:
            if not probe and (k not in sampled or not (miss or uncertain)):
                continue
        elif k not in sampled:
            continue
        if q.seconds > seconds:
            too_long = True
            continue
        signals = dict(
            unseen=not any(a.independent for a in past),
            chapter=(subject, meta["chapter"]) not in chapters,
            skill=q.skill != "Unclassified" and q.skill not in skills,
            difficulty=q.difficulty != "Unknown" and q.difficulty not in difficulties,
            foundation=k in session.config["foundations"],
            confident_miss=miss and latest.confidence == "Fully confident",
            miss=miss,
            uncertain=uncertain,
            priority=session.config["confidence"].get(subject) == "Low",
        )
        codes = [key for key, active in signals.items() if active]
        score = sum(rules["weights"][key] for key in codes)
        # Single bounded aggregate historical tie-breaker (max +0.15, zero restricted text/refs!)
        # Applied strictly in Preview; Reviewed/Demo stay pure student-evidence + syllabus order.
        hist_bw = 0.0
        try:
            from intelligence.historical_learning import bounded_aggregate_weight

            hist_bw = bounded_aggregate_weight(k)["weight"]
        except Exception:
            hist_bw = 0.0
        if hist_bw > 0 and session.workspace == "Preview":
            score = round(score + hist_bw, 4)
            codes.append("historical_aggregate_tiebreak")
        if stage == 1:
            rank = (subjects[subject] / allocation, -score)
            codes.append("subject_allocation")
            reason = "Sample a distinct objective within the subject allocation."
        elif probe:
            codes.append("reviewed_prerequisite")
            rank = (0, probe["priority"], -score)
            reason = "Check one reviewed prerequisite after repeated independent misses. The cause is uncertain."
        elif stage == 2:
            rank = (1, -score)
            codes.append("follow_up")
            reason = "Investigate a recent error or uncertain response using a different family."
        else:
            rank = (not (miss or uncertain), -score)
            codes.append("independent_confirmation")
            reason = "Confirm or challenge earlier evidence with a fresh family."
        details = dict(
            reason=reason,
            codes=codes,
            score=score,
            rank=list(rank),
            probe_for=probe["target"] if probe else None,
            dependency=probe,
            prior_attempts=[a.pk for a in past[:3]],
            subject_counts=dict(subjects),
            remaining_seconds=seconds,
            question_code=q.code,
            version=q.version,
            syllabus=q.syllabus,
            family=q.family,
            concept=k,
            skill=q.skill,
            difficulty=q.difficulty,
        )
        ranked.append(((rank, q.seconds, q.code, q.version, q.pk), q, details))
    if ranked:
        _, q, details = min(ranked, key=lambda x: x[0])
        details["eligible_count"] = len(ranked)
        return q, details
    if too_long:
        return None, "Remaining time cannot fit another eligible item"
    if stage == 1 and all(subjects[s] >= n for s, n in rules["allocation"].items()):
        return None, "Subject allocation reached"
    if stage == 2 and probes:
        return None, "No fresh eligible questions for the reviewed prerequisite"
    if (
        stage == 2
        and not probes
        and not any(
            evidence[k]
            and (
                not evidence[k][0].independent
                or not evidence[k][0].correct
                or evidence[k][0].confidence in ("Partially confident", "Unsure")
            )
            for k in sampled - used
        )
    ):
        return None, "No further investigation indicated"
    if stage == 3 and sampled and sampled <= used:
        return None, "Available targets checked"
    return None, "No fresh eligible questions for this stage"


def sequence(session):
    return list(session.items.select_related("attempt__question", "attempt__mistake"))


def stop(session, reason):
    session.stops.append(
        dict(
            stage=session.stage, name=session.title, reason=reason, at=now().isoformat()
        )
    )


def finish(session, state):
    from .diagnostic_report import report

    session.state = state
    session.ended = now()
    session.paused = None
    session.snapshot = report(session)
    if session.state == "Finished" and session.snapshot["gaps"]:
        session.state = "Partial"
        session.snapshot["state"] = "Partial"
    session.save()


def advance(session):
    """Inside a locked transition, issue at most one new question."""
    items = sequence(session)
    candidates = pool(session)
    while True:
        b = budget(session, items)
        if not b["seconds"]:
            reason = "Time budget reached"
        elif not b["remaining"]:
            reason = "Question budget reached"
        else:
            q, reason = select(session, items, candidates, b["seconds"])
            if q:
                order = list(range(4))
                if q.shuffle_safe:
                    SystemRandom().shuffle(order)
                reason["remaining_questions"] = b["remaining"]
                reason["secondary"] = sorted(q.secondary.values_list("pk", flat=True))
                reason["prerequisites"] = sorted(
                    q.prerequisites.values_list("pk", flat=True)
                )
                attempt = Attempt.objects.create(
                    user=session.user,
                    question=q,
                    workspace=session.workspace,
                    family=q.family,
                    option_order=order,
                )
                session.save()
                return DiagnosticItem.objects.create(
                    session=session,
                    attempt=attempt,
                    stage=session.stage,
                    position=len(items) + 1,
                    selection=reason,
                    clock=attempt.started,
                )
        stop(session, reason)
        if session.stage == len(STAGES) or not items:
            partial = any(
                s["reason"].startswith(("No fresh", "Remaining", "Time"))
                for s in session.stops
            )
            finish(session, "Partial" if partial else "Finished")
            return None
        session.stage += 1


@transaction.atomic
def begin(user, mode, minutes=None, questions=None, version=None):
    lock_student(user)
    if mode not in ("Demo", "Preview", "Reviewed") or not hasattr(user, "profile"):
        raise ValidationError("Choose a workspace and complete your profile.")
    if mode == "Preview":
        from .preview import can_use_preview

        if not can_use_preview(user):
            raise ValidationError(
                "Private Preview access is not enabled for this account."
            )
    if (
        user.diagnostics.filter(ended=None).exists()
        or user.attempt_set.filter(submitted=None).exists()
    ):
        raise ValidationError("Resume the current check first.")
    config = policy()
    if mode == "Preview":
        config["version"] = "preview-full-syllabus-v2"
        config["ready"] = False
        config["provisional"] = True
        config["rules"] = dict(
            config["rules"],
            questions=[50, 25, 15],
            minutes=[75, 40, 25],
            allocation={"Physics": 20, "Chemistry": 20, "Biology": 15},
            purposes=["Diagnostic", "Practice", "Retest", "Retention"],
        )
    if mode == "Reviewed" and not config["ready"]:
        raise ValidationError(
            "Reviewed diagnostics are unavailable. Academic sign-off and approved inventory are required."
        )
    allowed_ver_states = (
        ["Official", "Provisional", "Draft"]
        if mode == "Preview"
        else ["Official", "Provisional"]
    )
    versions = SyllabusVersion.objects.filter(
        state__in=allowed_ver_states
    ).order_by("-year", "-created")
    syllabus = (
        None
        if mode == "Demo"
        else (versions.filter(pk=version).first() if version else versions.first())
    )
    if mode in ("Reviewed", "Preview") and not syllabus:
        raise ValidationError("No published syllabus available.")
    for key, cap in (("minutes", minutes), ("questions", questions)):
        if cap is not None:
            if type(cap) is not int or cap < 1:
                raise ValidationError("Choose positive stage limits.")
            config["rules"][key] = [min(cap, x) for x in config["rules"][key]]
    catalog = scope(mode, syllabus)
    foundations = []
    chapter_confidence = {}
    if mode == "Preview" and syllabus:
        from .models import ChapterConfidence

        chapter_confidence = {
            r.node.name: {"status": r.status, "confidence": r.confidence}
            for r in ChapterConfidence.objects.filter(
                user=user, syllabus=syllabus
            ).select_related("node")
        }
    if mode == "Reviewed":
        foundations = sorted(
            set(
                syllabus.edges.filter(
                    review="Reviewed",
                    kind="Required",
                    source_id__in=catalog,
                    target_id__in=catalog,
                ).values_list("source_id", flat=True)
            )
        )
    config.update(
        scope=catalog,
        confidence=preparation(user)["confidence"],
        chapter_confidence=chapter_confidence,
        foundations=foundations,
    )
    if mode == "Preview":
        from intelligence.historical_learning import (
            DEFAULT_RESERVE_POLICY,
            SUMMARY_PATH,
            _read_json,
        )

        hs = _read_json(SUMMARY_PATH)
        config["historical_intelligence"] = {
            "sample_size": hs.get("sample_size", {}).get("primary_extracted_questions", 0),
            "sessions": hs.get("distinct_exam_sessions", 0),
            "format_pct": hs.get("format_pct", {}),
            "protect_mock_reserve": DEFAULT_RESERVE_POLICY.protect_mock_reserve,
            "block_seen_families": DEFAULT_RESERVE_POLICY.block_seen_families,
            "rights_verified": False,
        }
    session = DiagnosticSession.objects.create(
        user=user, workspace=mode, syllabus=syllabus, config=config
    )
    advance(session)
    return session


def pause(session, item):
    if item:
        item.seconds = elapsed(item)
        item.clock = None
        item.save()
        Attempt.objects.filter(pk=item.attempt_id).update(parked=True)
    session.state = "Paused"
    session.paused = now()
    session.revision += 1
    session.save()


@transaction.atomic
def transition(user, pk, command, revision):
    lock_student(user)
    session = DiagnosticSession.objects.select_for_update().get(user=user, pk=pk)
    if session.ended or session.revision != revision:
        return session
    item = (
        session.items.filter(attempt__submitted=None).select_related("attempt").first()
    )
    if command == "pause" and session.state == "Running":
        pause(session, item)
        return session
    session.revision += 1
    if command == "resume" and session.state == "Paused":
        if user.attempt_set.filter(submitted=None, parked=False).exists():
            raise ValidationError("Finish your current practice check before resuming.")
        session.paused = None
        session.state = "Running"
        if item:
            Attempt.objects.filter(pk=item.attempt_id).update(parked=False)
            item.clock = now()
            item.save()
        session.save()
    elif command in ("finish", "cancel"):
        if item:
            discard(item)
        stop(
            session,
            "Student cancelled" if command == "cancel" else "Student ended early",
        )
        finish(session, "Cancelled" if command == "cancel" else "Partial")
    elif command == "next" and not item and session.state == "Running":
        advance(session)
    return session


def discard(item):
    item.seconds = elapsed(item)
    item.clock = None
    item.original = {"discarded": True}
    item.save()
    Attempt.objects.filter(pk=item.attempt_id).update(
        answer=None, confidence="", parked=False, invalid=True, submitted=now()
    )


def record(item, a):
    item.seconds = elapsed(item)
    item.clock = None
    item.original = dict(
        answer=a.answer,
        confidence=a.confidence,
        correct=a.correct,
        independent=a.independent,
        order=a.option_order,
        submitted=a.submitted.isoformat(),
    )
    item.save()
    session = item.session
    session.revision += 1
    session.save(update_fields=["revision"])


def open_issue(a):
    return (
        Mistake.objects.filter(
            origin__user=a.user,
            origin__workspace=a.workspace,
            origin__question__concept_id=a.question.concept_id,
            origin__invalid=False,
            recurrence_of=None,
            status__in=["Correction assigned", "Reopened"],
        )
        .exclude(origin=a)
        .order_by("pk")
        .first()
    )


def readiness():
    """Inventory ceiling before personal exposure, similarity and time limits."""
    version = (
        SyllabusVersion.objects.filter(state__in=["Provisional", "Official"])
        .order_by("-year", "-created")
        .first()
    )
    config = policy()
    catalog = scope("Reviewed", version)
    bank = defaultdict(set)
    if catalog:
        qs = inventory("Reviewed", purposes=config["rules"]["purposes"]).filter(
            syllabus=version.pk, concept_id__in=catalog
        )
        for key, family in qs.values_list("concept_id", "family"):
            bank[key].add(family)
    rows = []
    for subject in SUBJECTS:
        ids = [k for k, m in catalog.items() if m["subject"] == subject]
        rows.append(
            dict(
                subject=subject,
                allocation=config["rules"]["allocation"][subject],
                scope=len(ids),
                covered=sum(bool(bank[k]) for k in ids),
                three=sum(len(bank[k]) >= 3 for k in ids),
                families=len({f for k in ids for f in bank[k]}),
            )
        )
    return dict(syllabus=version, config=config, subjects=rows)
