"""Phase 51F.1 — Persistent Mock Examination Service Layer.

Reuses study/mock_engine.py blueprints/rules and connects submitted mock evidence
to Orbit's existing Attempt, Mistake, LearningEvent, and Planner engines WITHOUT:
- leaking correct answers or explanations before submission,
- allowing edits after timer expiry or submission,
- resetting timers on refresh or reopening,
- allowing duplicate question families within one mock,
- silently reusing exhausted families as fresh assessments,
- double-scoring concurrent/repeated submissions, or
- falsely labeling unverified or original questions as authentic official PYQs.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import timedelta
from random import SystemRandom
from typing import Any

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, transaction
from django.utils import timezone

from .mock_engine import MOCK_BLUEPRINTS
from .models import (
    Attempt,
    LearningEvent,
    Mistake,
    MockBlueprint,
    MockExamItem,
    MockExamResponse,
    MockExamSession,
    Question,
)

DEFAULT_MARKING = {"correct": 4, "wrong": -1, "blank": 0}
FULL_QUOTAS = {"Physics": 45, "Chemistry": 45, "Biology": 90}
SUBJECT_ORDER = ("Physics", "Chemistry", "Biology")
CONFIDENCE_LEVELS = ("Guess", "Not sure", "Mostly sure", "Fully confident")
HIGH_CONF_LABELS = frozenset({"Fully confident", "Sure"})

DEFAULT_BLUEPRINTS: tuple[dict[str, Any], ...] = (
    {
        "code": "neet_full_180_provisional",
        "label": "Full-Length NEET Mock (180 Qs · 180 min · Provisional 2027)",
        "mode_kind": "full",
        "duration_minutes": 180,
        "marking": DEFAULT_MARKING,
        "subject_quotas": FULL_QUOTAS,
        "total_questions": 180,
        "provisional_rules": True,
        "rule_source_note": (
            "NEET UG 2027 official bulletin not yet published by NTA (nta.ac.in / neet.nta.nic.in). "
            "Follows latest published pattern: 180 compulsory MCQs (45 Phy, 45 Chem, 90 Bio), 180 min, +4/-1/0."
        ),
        "is_historical": False,
    },
    {
        "code": "baseline_diagnostic_180_provisional",
        "label": "Mandatory Full-Syllabus Baseline Diagnostic (180 Qs · 180 min · Provisional)",
        "mode_kind": "full",
        "duration_minutes": 180,
        "marking": DEFAULT_MARKING,
        "subject_quotas": FULL_QUOTAS,
        "total_questions": 180,
        "provisional_rules": True,
        "rule_source_note": (
            "Full-syllabus baseline diagnostic using balanced difficulty & independent families. "
            "Never silently shortened below 180 questions."
        ),
        "is_historical": False,
    },
    {
        "code": "subject_mock_45",
        "label": "Subject-Wise Timed Mock (45 Qs · 45 min)",
        "mode_kind": "subject",
        "duration_minutes": 45,
        "marking": DEFAULT_MARKING,
        "subject_quotas": {},
        "total_questions": 45,
        "provisional_rules": True,
        "rule_source_note": "Timed single-subject simulation under provisional +4/-1/0 rules.",
        "is_historical": False,
    },
    {
        "code": "chapter_test_15",
        "label": "Chapter-Wise Timed Test (15 Qs · 18 min)",
        "mode_kind": "chapter",
        "duration_minutes": 18,
        "marking": DEFAULT_MARKING,
        "subject_quotas": {},
        "total_questions": 15,
        "provisional_rules": True,
        "rule_source_note": "Short chapter mastery check under provisional +4/-1/0 rules.",
        "is_historical": False,
    },
    {
        "code": "weak_concepts_20",
        "label": "Weak-Concepts Targeted Test (20 Qs · 25 min)",
        "mode_kind": "weak",
        "duration_minutes": 25,
        "marking": DEFAULT_MARKING,
        "subject_quotas": {},
        "total_questions": 20,
        "provisional_rules": True,
        "rule_source_note": "Prioritizes missed or unassessed concepts using fresh unseen families.",
        "is_historical": False,
    },
    {
        "code": "custom_practice_test",
        "label": "Custom Timed Practice Test",
        "mode_kind": "custom",
        "duration_minutes": 30,
        "marking": DEFAULT_MARKING,
        "subject_quotas": {},
        "total_questions": 20,
        "provisional_rules": True,
        "rule_source_note": "Student-configured subset; untimed practice stays separate at /practice/.",
        "is_historical": False,
    },
    {
        "code": "historical_verified_paper",
        "label": "Verified Historical Paper (Strict Rights & Official Key Gate)",
        "mode_kind": "historical",
        "duration_minutes": 180,
        "marking": DEFAULT_MARKING,
        "subject_quotas": {},
        "total_questions": 180,
        "provisional_rules": False,
        "rule_source_note": "Only 100%-complete, rights-verified, official NTA/CBSE final-keyed papers allowed.",
        "is_historical": True,
    },
)


class InsufficientSupplyError(ValueError):
    """Raised when unseen family-distinct questions cannot satisfy a strict mock blueprint."""

    def __init__(self, message: str, shortfalls: dict[str, int]):
        super().__init__(message)
        self.shortfalls = shortfalls


def ensure_default_blueprints() -> dict[str, MockBlueprint]:
    """Read-first seed of canonical mock blueprints; graceful in-memory fallback on read-only DB."""
    existing = {b.code: b for b in MockBlueprint.objects.all()}
    if len(existing) >= len(DEFAULT_BLUEPRINTS):
        return existing
    for spec in DEFAULT_BLUEPRINTS:
        if spec["code"] in existing:
            continue
        try:
            bp, _ = MockBlueprint.objects.get_or_create(
                code=spec["code"],
                defaults={k: v for k, v in spec.items() if k != "code"},
            )
            existing[bp.code] = bp
        except DatabaseError:
            existing[spec["code"]] = MockBlueprint(**spec)
    return existing


def _base_question_qs(workspace: str):
    """Workspace-isolated original non-Guided independent pool."""
    state_filter = (
        "Pending"
        if workspace == "Preview"
        else ("Demo" if workspace == "Demo" else "Approved")
    )
    return (
        Question.objects.select_related("concept", "reference")
        .filter(state=state_filter, demo=(workspace == "Demo"))
        .exclude(code__startswith="p5e-gap-")
        .exclude(purpose="Guided")
    )


def exposed_families_for(user, workspace: str) -> set[str]:
    """Return every question family already exposed to this user via Attempts OR prior mocks."""
    att_fams = set(
        Attempt.objects.filter(user=user, workspace=workspace)
        .select_related("question")
        .values_list("question__family", flat=True)
    )
    mock_fams = set(
        MockExamItem.objects.filter(session__user=user, session__workspace=workspace)
        .values_list("family_snapshot", flat=True)
    )
    return {f for f in (att_fams | mock_fams) if f}


def audit_consecutive_mock_supply(
    workspace: str,
    *,
    counts: tuple[int, ...] = (3, 5, 10),
    excluded_families: set[str] | None = None,
) -> dict[str, Any]:
    """Measure exact family-distinct supply, shortfalls, difficulty & format distributions."""
    qs = _base_question_qs(workspace)
    if excluded_families:
        qs = qs.exclude(family__in=excluded_families)

    by_subj_fams: dict[str, set[str]] = defaultdict(set)
    by_subj_diff: dict[str, Counter[str]] = defaultdict(Counter)
    by_subj_kind: dict[str, Counter[str]] = defaultdict(Counter)
    concepts: set[str] = set()
    total_rows = 0

    for q in qs.order_by("concept_id", "family", "id"):
        subj = q.concept.subject
        total_rows += 1
        concepts.add(q.concept_id)
        if q.family not in by_subj_fams[subj]:
            by_subj_fams[subj].add(q.family)
            by_subj_diff[subj][q.difficulty or "Unknown"] += 1
            by_subj_kind[subj][q.kind or "Single MCQ"] += 1

    per_subject = {}
    max_full_mocks = None
    for subj in SUBJECT_ORDER:
        req = FULL_QUOTAS[subj]
        avail = len(by_subj_fams[subj])
        cap = avail // req
        max_full_mocks = cap if max_full_mocks is None else min(max_full_mocks, cap)
        per_subject[subj] = {
            "unique_families": avail,
            "required_per_mock": req,
            "max_consecutive_mocks": cap,
            "difficulty": dict(by_subj_diff[subj]),
            "formats": dict(by_subj_kind[subj]),
        }

    milestones = {}
    for n in counts:
        shortfalls = {}
        for subj in SUBJECT_ORDER:
            need = n * FULL_QUOTAS[subj]
            have = len(by_subj_fams[subj])
            if have < need:
                shortfalls[subj] = need - have
        milestones[str(n)] = {
            "target_mocks": n,
            "feasible": len(shortfalls) == 0,
            "shortfalls": shortfalls,
        }

    return {
        "workspace": workspace,
        "total_candidate_rows": total_rows,
        "distinct_concepts": len(concepts),
        "max_full_mocks": max_full_mocks or 0,
        "per_subject": per_subject,
        "milestones": milestones,
        "excluded_families_count": len(excluded_families or ()),
        "note": (
            "Independent non-Guided families only. Guided teaching items are deliberately reserved "
            "and never silently mixed into timed mock assessments."
        ),
    }


def _parse_notes(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (TypeError, ValueError):
        return {}


def _weak_concept_ids(user, workspace: str) -> list[str]:
    """Identify concepts with open mistakes or recent incorrect attempts first."""
    missed = list(
        Mistake.objects.filter(
            origin__user=user,
            origin__workspace=workspace,
            status__in=("Correction assigned", "Linked miss", "Reopened"),
        )
        .values_list("origin__question__concept_id", flat=True)
        .distinct()
    )
    wrong_recent = list(
        Attempt.objects.filter(
            user=user, workspace=workspace, submitted__isnull=False, correct=False
        )
        .order_by("-submitted")
        .values_list("question__concept_id", flat=True)[:60]
    )
    return list(dict.fromkeys([c for c in (missed + wrong_recent) if c]))


def _shuffle_options(q: Question, rng: SystemRandom) -> tuple[list[Any], list[int]]:
    opts = list(q.options) if isinstance(q.options, list) else []
    order = list(range(len(opts)))
    if len(order) > 1:
        rng.shuffle(order)
    return [opts[i] for i in order], order


def _chapter_confidence_map(user) -> dict[str, dict[str, Any]]:
    """Read student's subjective chapter confidence map (read-only)."""
    from .models import ChapterConfidence

    out: dict[str, dict[str, Any]] = {}
    for row in ChapterConfidence.objects.filter(user=user).select_related("node"):
        name = (row.node.name or "").strip().lower()
        if not name:
            continue
        out[name] = {"status": row.status, "confidence": row.confidence}
    return out


def _difficulty_rank_for_confidence(difficulty: str, conf_info: dict[str, Any] | None) -> int:
    """Rank question difficulty to match chapter confidence (never skips a chapter!)."""
    diff = (difficulty or "Medium").strip()
    if not conf_info:
        order = ("Medium", "Easy", "Hard")
    else:
        status = conf_info.get("status")
        val = conf_info.get("confidence")
        if status == "not_studied" or (val is not None and val < 40):
            order = ("Easy", "Medium", "Hard")
        elif val is not None and val >= 75:
            order = ("Hard", "Medium", "Easy")
        else:
            order = ("Medium", "Easy", "Hard")
    return order.index(diff) if diff in order else 1


def _pick_family_distinct(
    qs,
    *,
    target: int,
    seen_families: set[str],
    rng: SystemRandom,
    prefer_weights: dict[str, float] | None = None,
    chapter_confidence: dict[str, dict[str, Any]] | None = None,
) -> list[Question]:
    """Group by family, pick across concepts for coverage (confidence-adaptive + bounded historical tie-break)."""
    by_concept: dict[str, list[Question]] = defaultdict(list)
    for q in qs.order_by("concept_id", "family", "id"):
        if q.family in seen_families:
            continue
        by_concept[q.concept_id].append(q)
    if chapter_confidence:
        for ck, bucket in by_concept.items():
            rng.shuffle(bucket)
            bucket.sort(
                key=lambda q: _difficulty_rank_for_confidence(
                    q.difficulty,
                    chapter_confidence.get((q.concept.chapter or "").strip().lower()),
                )
            )
    # Round-robin concepts for broad syllabus coverage inside every mock!
    concept_keys = list(by_concept.keys())
    rng.shuffle(concept_keys)
    if prefer_weights:
        concept_keys.sort(key=lambda ck: -float(prefer_weights.get(ck, 0.0)))
    picked: list[Question] = []
    idx = 0
    while len(picked) < target and concept_keys:
        next_round = []
        for ck in concept_keys:
            bucket = by_concept[ck]
            chosen = None
            while bucket:
                cand = bucket.pop(0)
                if cand.family not in seen_families:
                    chosen = cand
                    break
            if chosen is not None:
                seen_families.add(chosen.family)
                picked.append(chosen)
                if bucket:
                    next_round.append(ck)
                if len(picked) >= target:
                    break
        concept_keys = next_round
        idx += 1
        if idx > 1000:
            break
    return picked


@transaction.atomic
def create_mock_session(
    user,
    workspace: str,
    *,
    mode_kind: str = "full",
    subject_filter: str = "",
    chapter_filter: str = "",
    concept_ids: list[str] | None = None,
    question_count: int | None = None,
    duration_minutes: int | None = None,
    strict_timed: bool = True,
    historical_session_id: str = "",
    allow_partial_custom: bool = False,
) -> MockExamSession:
    """Atomically assemble & freeze a fresh, family-distinct persistent MockExamSession."""
    blueprints = ensure_default_blueprints()
    rng = SystemRandom()
    exposed = exposed_families_for(user, workspace)
    base_qs = _base_question_qs(workspace).exclude(family__in=exposed)
    seen_families: set[str] = set()
    picked: list[Question] = []
    shortfalls: dict[str, int] = {}
    is_historical = False
    marking = dict(DEFAULT_MARKING)
    provisional = True

    if mode_kind == "historical":
        from intelligence.pyq_engine import (
            HISTORICAL_EXAM_RULES,
            evaluate_full_paper_eligibility,
        )

        if not historical_session_id:
            raise InsufficientSupplyError(
                "No verified historical session selected. Unverified PDFs stay analytics-only.",
                {"historical": 1},
            )
        hist_qs = list(
            Question.objects.select_related("concept", "reference")
            .filter(
                reference__category__in=("Historical", "PYQ", "Official paper"),
                demo=False,
            )
            .exclude(state__in=("Rejected", "Invalidated"))
        )
        matching = [
            q
            for q in hist_qs
            if _parse_notes(q.notes).get("session_id") == historical_session_id
        ]
        # Determine expected slots from historical rules when available
        exp_slots = len(matching) if matching else 180
        elig = evaluate_full_paper_eligibility(
            session_id=historical_session_id,
            expected_slots=exp_slots,
            records=matching,
        )
        if not elig["can_run_full_exam"]:
            raise InsufficientSupplyError(
                "Historical paper is not eligible for authentic exam mode: "
                + ", ".join(elig["blockers"]),
                {"historical": max(1, elig["expected_slots"] - elig["playable_count"])},
            )
        picked = matching
        is_historical = True
        provisional = False
        bp = blueprints["historical_verified_paper"]
        dur = duration_minutes or int(
            HISTORICAL_EXAM_RULES.get("2025_plus", {}).get("duration_minutes", 180)
        )
        title = f"Verified Historical Paper · {historical_session_id}"
    elif mode_kind in ("full", "baseline_180"):
        bp = blueprints[
            "baseline_diagnostic_180_provisional"
            if mode_kind == "baseline_180"
            else "neet_full_180_provisional"
        ]
        # Safe aggregate historical tie-breaker (decoupled from playable PYQs = 0!)
        try:
            from intelligence.historical_learning import bounded_aggregate_weight

            hist_weights = {
                cid: bounded_aggregate_weight(cid)["weight"]
                for cid in base_qs.values_list("concept_id", flat=True).distinct()
            }
        except Exception:
            hist_weights = {}
        chap_conf = _chapter_confidence_map(user) if mode_kind == "baseline_180" else None
        # Order subjects cleanly: Physics → Chemistry → Biology
        for subj in SUBJECT_ORDER:
            quota = FULL_QUOTAS[subj]
            got = _pick_family_distinct(
                base_qs.filter(concept__subject=subj),
                target=quota,
                seen_families=seen_families,
                rng=rng,
                prefer_weights=hist_weights,
                chapter_confidence=chap_conf,
            )
            picked.extend(got)
            if len(got) < quota:
                shortfalls[subj] = quota - len(got)
        if shortfalls and (mode_kind == "baseline_180" or not allow_partial_custom):
            raise InsufficientSupplyError(
                f"Insufficient fresh family-distinct questions for full 180-Q mock: {shortfalls}. "
                "Previously exposed families are never silently reused and 180-Q baseline is never shortened.",
                shortfalls,
            )
        dur = duration_minutes or bp.duration_minutes
        title = (
            "180-Q Confidence-Adaptive Baseline Diagnostic (720 Marks · Provisional)"
            if mode_kind == "baseline_180"
            else "Full-Length NEET Mock (180 Qs · Provisional)"
        )
    elif mode_kind == "subject":
        subj = subject_filter if subject_filter in SUBJECT_ORDER else "Physics"
        bp = blueprints["subject_mock_45"]
        target = int(question_count or (90 if subj == "Biology" else 45))
        target = max(1, min(90, target))
        picked = _pick_family_distinct(
            base_qs.filter(concept__subject=subj),
            target=target,
            seen_families=seen_families,
            rng=rng,
        )
        if len(picked) < target:
            shortfalls[subj] = target - len(picked)
            if not allow_partial_custom:
                raise InsufficientSupplyError(
                    f"Insufficient fresh {subj} families: need {target}, have {len(picked)}.",
                    shortfalls,
                )
        dur = duration_minutes or max(10, target)
        title = f"{subj} Timed Mock ({len(picked)} Qs)"
    elif mode_kind == "chapter":
        bp = blueprints["chapter_test_15"]
        qs = base_qs
        if subject_filter in SUBJECT_ORDER:
            qs = qs.filter(concept__subject=subject_filter)
        if chapter_filter:
            qs = qs.filter(concept__chapter=chapter_filter)
        target = max(1, min(45, int(question_count or bp.total_questions)))
        picked = _pick_family_distinct(
            qs, target=target, seen_families=seen_families, rng=rng
        )
        if len(picked) < target:
            shortfalls["chapter"] = target - len(picked)
            if not picked or not allow_partial_custom:
                raise InsufficientSupplyError(
                    f"Insufficient fresh chapter families: need {target}, have {len(picked)}.",
                    shortfalls,
                )
        dur = duration_minutes or max(5, round(target * 1.2))
        title = f"Chapter Test · {chapter_filter or subject_filter or 'Mixed'} ({len(picked)} Qs)"
    elif mode_kind == "weak":
        bp = blueprints["weak_concepts_20"]
        weak_ids = _weak_concept_ids(user, workspace)
        target = max(1, min(45, int(question_count or bp.total_questions)))
        if weak_ids:
            picked = _pick_family_distinct(
                base_qs.filter(concept_id__in=weak_ids),
                target=target,
                seen_families=seen_families,
                rng=rng,
            )
        if len(picked) < target:
            extra = _pick_family_distinct(
                base_qs,
                target=target - len(picked),
                seen_families=seen_families,
                rng=rng,
            )
            picked.extend(extra)
        if len(picked) < target:
            shortfalls["weak"] = target - len(picked)
            if not picked or not allow_partial_custom:
                raise InsufficientSupplyError(
                    f"Insufficient fresh families for weak-concept test: need {target}, have {len(picked)}.",
                    shortfalls,
                )
        dur = duration_minutes or max(10, round(target * 1.25))
        title = f"Weak-Concept Targeted Test ({len(picked)} Qs)"
    else:  # custom
        bp = blueprints["custom_practice_test"]
        qs = base_qs
        if subject_filter in SUBJECT_ORDER:
            qs = qs.filter(concept__subject=subject_filter)
        if chapter_filter:
            qs = qs.filter(concept__chapter=chapter_filter)
        if concept_ids:
            qs = qs.filter(concept_id__in=concept_ids)
        target = max(1, min(180, int(question_count or bp.total_questions)))
        picked = _pick_family_distinct(
            qs, target=target, seen_families=seen_families, rng=rng
        )
        if not picked:
            raise InsufficientSupplyError(
                "No fresh unseen independent families match the selected custom filters.",
                {"custom": target},
            )
        if len(picked) < target:
            shortfalls["custom"] = target - len(picked)
        dur = duration_minutes or max(5, round(len(picked) * 1.2))
        title = f"Custom Timed Test ({len(picked)} Qs)"

    # Re-ensure blueprint exists in DB if fallback object was used
    if bp.pk is None:
        bp, _ = MockBlueprint.objects.get_or_create(
            code=bp.code,
            defaults={
                "label": bp.label,
                "mode_kind": bp.mode_kind,
                "duration_minutes": bp.duration_minutes,
                "marking": bp.marking,
                "subject_quotas": bp.subject_quotas,
                "total_questions": bp.total_questions,
                "provisional_rules": bp.provisional_rules,
                "rule_source_note": bp.rule_source_note,
                "is_historical": bp.is_historical,
            },
        )

    now_ts = timezone.now()
    session = MockExamSession.objects.create(
        user=user,
        workspace=workspace,
        blueprint=bp,
        mode_kind=mode_kind,
        title=title[:160],
        subject_filter=subject_filter[:24],
        chapter_filter=chapter_filter[:140],
        state="Running",
        provisional_rules=provisional,
        is_historical=is_historical,
        historical_session_id=historical_session_id[:64],
        strict_timed=bool(strict_timed),
        marking_snapshot=marking,
        duration_minutes=max(1, min(360, int(dur))),
        started_at=now_ts,
        expires_at=now_ts + timedelta(minutes=max(1, min(360, int(dur)))),
        current_position=1,
        subject_seconds={s: 0 for s in SUBJECT_ORDER},
        shortfalls=shortfalls,
    )

    items_to_create = []
    for pos, q in enumerate(picked, 1):
        notes = _parse_notes(q.notes)
        disp_opts, order = _shuffle_options(q, rng)
        raw_acc = notes.get("accepted_keys") if is_historical else None
        acc_keys = (
            [int(k) for k in raw_acc if isinstance(k, int) and 0 <= k <= 3]
            if isinstance(raw_acc, list)
            else []
        )
        items_to_create.append(
            MockExamItem(
                session=session,
                position=pos,
                question=q,
                family_snapshot=q.family,
                subject_snapshot=q.concept.subject,
                chapter_snapshot=q.concept.chapter,
                concept_code_snapshot=q.concept_id,
                difficulty_snapshot=q.difficulty or "Unknown",
                kind_snapshot=q.kind or "Single MCQ",
                stem_snapshot=q.stem,
                options_snapshot=disp_opts,
                option_order=order,
                key_snapshot=q.key,
                accepted_keys_snapshot=acc_keys,
                dropped_snapshot=bool(notes.get("dropped")) if is_historical else False,
                explanation_snapshot=q.explanation or "",
                diagram_snapshot=q.diagram or "",
                was_previously_exposed=(q.family in exposed),
                provenance_snapshot={
                    "code": q.code,
                    "source": q.source,
                    "state": q.state,
                    "syllabus": q.syllabus,
                    "is_historical": is_historical,
                    "historical_session_id": historical_session_id,
                    "key_authority": notes.get("key_authority", "orbit_original"),
                },
            )
        )
    MockExamItem.objects.bulk_create(items_to_create, batch_size=100)
    created_items = list(session.items.order_by("position"))
    MockExamResponse.objects.bulk_create(
        [MockExamResponse(item=it) for it in created_items], batch_size=100
    )
    return session


def get_owned_session(user, public_id) -> MockExamSession:
    """Strictly owner-scoped session lookup; raises PermissionDenied on cross-student access."""
    session = (
        MockExamSession.objects.select_related("blueprint")
        .filter(public_id=public_id)
        .first()
    )
    if session is None:
        raise PermissionDenied
    if session.user_id != user.id:
        raise PermissionDenied
    return session


def seconds_remaining(session: MockExamSession, *, at=None) -> int:
    if session.state != "Running":
        return 0
    now_ts = at or timezone.now()
    return max(0, int((session.expires_at - now_ts).total_seconds()))


def build_palette_rows(session: MockExamSession) -> list[dict[str, Any]]:
    """Build NTA-style navigation palette rows (zero answer leakage)."""
    rows = []
    qs = session.items.select_related("response").order_by("position")
    for it in qs:
        resp = getattr(it, "response", None)
        answered = resp is not None and resp.selected_display is not None
        reviewed = bool(resp and resp.marked_for_review)
        if answered and reviewed:
            status = "answered_and_marked"
        elif reviewed:
            status = "marked_for_review"
        elif answered:
            status = "answered"
        else:
            status = "unanswered"
        rows.append(
            {
                "position": it.position,
                "subject": it.subject_snapshot,
                "status": status,
                "answered": answered,
                "marked_for_review": reviewed,
            }
        )
    return rows


def build_active_question_payload(
    session: MockExamSession, item: MockExamItem
) -> dict[str, Any]:
    """Explicitly whitelisted active-exam payload — GUARANTEES zero answer/explanation leakage."""
    resp = getattr(item, "response", None)
    return {
        "position": item.position,
        "subject": item.subject_snapshot,
        "chapter": item.chapter_snapshot,
        "difficulty": item.difficulty_snapshot,
        "kind": item.kind_snapshot,
        "stem": item.stem_snapshot,
        "options": list(item.options_snapshot),
        "diagram": item.diagram_snapshot,
        "selected_display": resp.selected_display if resp else None,
        "marked_for_review": bool(resp.marked_for_review) if resp else False,
        "confidence": resp.confidence if resp else "",
        "seconds_spent": resp.seconds_spent if resp else 0,
        "total_questions": session.items.count(),
        "solution_revealed": False,
    }


@transaction.atomic
def save_mock_response(
    user,
    public_id,
    position: int,
    *,
    selected_display: int | None,
    mark_for_review: bool | None = None,
    confidence: str | None = None,
    delta_seconds: int = 0,
    next_position: int | None = None,
    at=None,
) -> dict[str, Any]:
    """Persist student answer under row lock, enforcing strict server-side timer & zero leakage."""
    session = (
        MockExamSession.objects.select_for_update()
        .filter(public_id=public_id)
        .first()
    )
    if session is None or session.user_id != user.id:
        raise PermissionDenied
    now_ts = at or timezone.now()
    if session.state != "Running":
        return {
            "accepted": False,
            "reason": "mock_already_submitted",
            "state": session.state,
            "seconds_remaining": 0,
            "solution_revealed": False,
        }
    if now_ts >= session.expires_at:
        finalize_mock_session(user, public_id, reason="auto_expired", at=now_ts)
        return {
            "accepted": False,
            "reason": "timer_expired_auto_submitted",
            "state": "Expired",
            "seconds_remaining": 0,
            "solution_revealed": False,
        }

    # MockExamItem is an immutable snapshot (INSERT, SELECT only for orbit_runtime).
    # MockExamSession & MockExamResponse are already locked via select_for_update() above!
    item = MockExamItem.objects.filter(session=session, position=position).first()
    if item is None:
        return {
            "accepted": False,
            "reason": "invalid_position",
            "state": session.state,
            "seconds_remaining": seconds_remaining(session, at=now_ts),
            "solution_revealed": False,
        }

    if selected_display is not None and (
        not isinstance(selected_display, int)
        or selected_display < 0
        or selected_display >= len(item.options_snapshot)
    ):
        return {
            "accepted": False,
            "reason": "invalid_option",
            "state": session.state,
            "seconds_remaining": seconds_remaining(session, at=now_ts),
            "solution_revealed": False,
        }

    resp, _ = MockExamResponse.objects.select_for_update().get_or_create(item=item)
    resp.selected_display = selected_display
    resp.selected_canonical = (
        int(item.option_order[selected_display])
        if selected_display is not None and selected_display < len(item.option_order)
        else None
    )
    if mark_for_review is not None:
        resp.marked_for_review = bool(mark_for_review)
    if confidence is not None and (confidence == "" or confidence in CONFIDENCE_LEVELS):
        resp.confidence = confidence
    bounded_delta = max(0, min(600, int(delta_seconds or 0)))
    if bounded_delta:
        resp.seconds_spent += bounded_delta
        subj_secs = dict(session.subject_seconds or {})
        subj_secs[item.subject_snapshot] = (
            int(subj_secs.get(item.subject_snapshot, 0)) + bounded_delta
        )
        session.subject_seconds = subj_secs
    resp.save()

    if next_position is not None:
        total = session.items.count()
        session.current_position = max(1, min(total, int(next_position)))
    session.save(update_fields=["subject_seconds", "current_position"])

    return {
        "accepted": True,
        "state": session.state,
        "position": item.position,
        "selected_display": resp.selected_display,
        "marked_for_review": resp.marked_for_review,
        "confidence": resp.confidence,
        "seconds_remaining": seconds_remaining(session, at=now_ts),
        "solution_revealed": False,
    }


def _infer_cause_honestly(
    *, correct_n: int, wrong_n: int, high_conf_wrong: int, repeat_count: int
) -> tuple[str, str]:
    """Never fabricate confirmed causes without adequate evidence; separate suspected vs confirmed."""
    if repeat_count >= 2:
        return ("confirmed_recurring_gap", "Multiple recorded misses on this concept across checks.")
    if high_conf_wrong >= 1:
        return ("suspected_misconception", "High-confidence incorrect response — investigate concept definition before retesting.")
    if wrong_n >= 2 and correct_n == 0:
        return ("suspected_concept_gap", "Repeated misses within this mock; insufficient multi-session evidence to confirm root cause.")
    return ("insufficient_evidence", "Single miss observed — verify with a fresh independent retest before classifying root cause.")


@transaction.atomic
def finalize_mock_session(
    user, public_id, *, reason: str = "manual", at=None
) -> dict[str, Any]:
    """Atomic, row-locked, IDEMPOTENT mock submission + analytics + post-mock learning wiring."""
    # Lock ONLY study_mockexamsession — do NOT select_related("blueprint") under FOR UPDATE,
    # because study_mockblueprint is intentionally SELECT-only for orbit_runtime!
    session = (
        MockExamSession.objects.select_for_update()
        .filter(public_id=public_id)
        .first()
    )
    if session is None or session.user_id != user.id:
        raise PermissionDenied

    # IDEMPOTENCY: double clicks / concurrent races return frozen snapshot with ZERO duplicate writes!
    if session.state != "Running" and session.result_snapshot:
        return session.result_snapshot

    now_ts = at or timezone.now()
    final_state = "Expired" if (reason == "auto_expired" or now_ts >= session.expires_at) else "Submitted"
    marking = session.marking_snapshot or DEFAULT_MARKING
    mc = int(marking.get("correct", 4))
    mw = int(marking.get("wrong", -1))
    mb = int(marking.get("blank", 0))

    items = list(
        MockExamItem.objects.select_related("question", "response").filter(session=session).order_by("position")
    )

    total_score = 0
    correct_n = wrong_n = blank_n = dropped_n = negative_marks = 0
    by_subject: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"score": 0, "max_score": 0, "correct": 0, "wrong": 0, "blank": 0, "seconds": 0}
    )
    by_chapter: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"subject": "", "correct": 0, "wrong": 0, "blank": 0, "score": 0}
    )
    by_concept: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"subject": "", "chapter": "", "correct": 0, "wrong": 0, "blank": 0, "high_conf_wrong": 0, "seconds": 0}
    )
    by_difficulty: dict[str, dict[str, int]] = defaultdict(
        lambda: {"correct": 0, "wrong": 0, "blank": 0}
    )
    by_format: dict[str, dict[str, int]] = defaultdict(
        lambda: {"correct": 0, "wrong": 0, "blank": 0}
    )
    by_confidence: dict[str, dict[str, int]] = defaultdict(
        lambda: {"correct": 0, "wrong": 0, "blank": 0}
    )
    high_conf_wrong_items: list[dict[str, Any]] = []
    review_items: list[dict[str, Any]] = []
    prior_wrong_concepts = set(
        Mistake.objects.filter(
            origin__user=user, origin__workspace=session.workspace
        ).values_list("origin__question__concept_id", flat=True)
    )
    repeated_mistakes: list[str] = []
    total_item_seconds = 0
    responses_to_update: list[MockExamResponse] = []
    attempts_for_mistakes: list[tuple[MockExamItem, MockExamResponse]] = []

    for it in items:
        resp = getattr(it, "response", None) or MockExamResponse.objects.create(item=it)
        subj = it.subject_snapshot
        chap = it.chapter_snapshot
        cid = it.concept_code_snapshot
        diff = it.difficulty_snapshot or "Unknown"
        kind = it.kind_snapshot or "Single MCQ"
        conf = resp.confidence or "Unspecified"
        ans = resp.selected_canonical
        total_item_seconds += resp.seconds_spent

        by_subject[subj]["max_score"] += mc
        by_subject[subj]["seconds"] += resp.seconds_spent
        by_chapter[chap]["subject"] = subj
        by_concept[cid]["subject"] = subj
        by_concept[cid]["chapter"] = chap
        by_concept[cid]["seconds"] += resp.seconds_spent

        if it.dropped_snapshot:
            dropped_n += 1
            outcome = "dropped"
            marks = mc
            total_score += mc
            by_subject[subj]["score"] += mc
        elif ans is None:
            blank_n += 1
            outcome = "unanswered"
            marks = mb
            total_score += mb
            by_subject[subj]["blank"] += 1
            by_subject[subj]["score"] += mb
            by_chapter[chap]["blank"] += 1
            by_chapter[chap]["score"] += mb
            by_concept[cid]["blank"] += 1
            by_difficulty[diff]["blank"] += 1
            by_format[kind]["blank"] += 1
            by_confidence[conf]["blank"] += 1
        else:
            valid_keys = (
                set(int(k) for k in it.accepted_keys_snapshot)
                if it.accepted_keys_snapshot
                else {int(it.key_snapshot)}
            )
            if ans in valid_keys:
                correct_n += 1
                outcome = "correct"
                marks = mc
                total_score += mc
                by_subject[subj]["correct"] += 1
                by_subject[subj]["score"] += mc
                by_chapter[chap]["correct"] += 1
                by_chapter[chap]["score"] += mc
                by_concept[cid]["correct"] += 1
                by_difficulty[diff]["correct"] += 1
                by_format[kind]["correct"] += 1
                by_confidence[conf]["correct"] += 1
                attempts_for_mistakes.append((it, resp))
            else:
                wrong_n += 1
                outcome = "wrong"
                marks = mw
                total_score += mw
                negative_marks += mw
                by_subject[subj]["wrong"] += 1
                by_subject[subj]["score"] += mw
                by_chapter[chap]["wrong"] += 1
                by_chapter[chap]["score"] += mw
                by_concept[cid]["wrong"] += 1
                by_difficulty[diff]["wrong"] += 1
                by_format[kind]["wrong"] += 1
                by_confidence[conf]["wrong"] += 1
                if conf in HIGH_CONF_LABELS:
                    by_concept[cid]["high_conf_wrong"] += 1
                    high_conf_wrong_items.append(
                        {"position": it.position, "concept_id": cid, "subject": subj, "confidence": conf}
                    )
                if cid in prior_wrong_concepts and cid not in repeated_mistakes:
                    repeated_mistakes.append(cid)
                attempts_for_mistakes.append((it, resp))

        resp.outcome = outcome
        resp.marks_awarded = marks
        responses_to_update.append(resp)

        # Resolve display letters/text strictly from frozen snapshot!
        selected_text = (
            it.options_snapshot[resp.selected_display]
            if resp.selected_display is not None and resp.selected_display < len(it.options_snapshot)
            else None
        )
        correct_disp = (
            it.option_order.index(it.key_snapshot)
            if it.key_snapshot in it.option_order
            else None
        )
        correct_text = (
            it.options_snapshot[correct_disp]
            if correct_disp is not None and correct_disp < len(it.options_snapshot)
            else None
        )
        review_items.append(
            {
                "position": it.position,
                "code": (it.provenance_snapshot or {}).get("code", ""),
                "concept_id": cid,
                "subject": subj,
                "chapter": chap,
                "difficulty": diff,
                "kind": kind,
                "stem": it.stem_snapshot,
                "diagram": it.diagram_snapshot,
                "selected_text": selected_text,
                "correct_text": correct_text,
                "outcome": outcome,
                "marks": marks,
                "confidence": conf,
                "seconds_spent": resp.seconds_spent,
                "explanation": it.explanation_snapshot,
                "was_previously_exposed": it.was_previously_exposed,
            }
        )

    MockExamResponse.objects.bulk_update(
        responses_to_update, ["outcome", "marks_awarded"], batch_size=100
    )

    # Connect mock evidence cleanly to existing Orbit engines (Attempt + Mistake + LearningEvent)!
    conf_map = {
        "Guess": "Guess",
        "Not sure": "Unsure",
        "Mostly sure": "Partially confident",
        "Fully confident": "Fully confident",
    }
    mistakes_created = 0
    for it, resp in attempts_for_mistakes:
        is_indep = not it.was_previously_exposed
        att = Attempt.objects.create(
            user=user,
            question=it.question,
            family=it.family_snapshot,
            workspace=session.workspace,
            independent=is_indep,
            answer=resp.selected_canonical,
            option_order=list(it.option_order),
            confidence=conf_map.get(resp.confidence, "Unsure"),
            correct=(resp.outcome == "correct"),
            submitted=now_ts,
            effective=it.question,
            learning_context={
                "source": "mock_exam",
                "mock_session": str(session.public_id),
                "mode_kind": session.mode_kind,
                "position": it.position,
                "concept_id": it.concept_code_snapshot,
            },
        )
        if resp.outcome == "wrong":
            Mistake.objects.create(
                origin=att,
                cause="Unclassified",
                note=f"From mock '{session.title}' Q{it.position} (suspected — needs investigation).",
                status="Correction assigned",
            )
            mistakes_created += 1
        LearningEvent.objects.create(
            attempt=att,
            event="mock_attempt",
            policy=session.blueprint.code,
            before={},
            after={
                "mock_session": str(session.public_id),
                "concept_id": it.concept_code_snapshot,
                "outcome": resp.outcome,
                "independent": is_indep,
                "confidence": resp.confidence,
            },
        )

    # Build concept-level findings & actionable post-mock recommendations
    concept_findings = []
    recommendations = []
    for cid, stats in sorted(
        by_concept.items(), key=lambda kv: (-kv[1]["wrong"], -kv[1]["high_conf_wrong"], kv[0])
    ):
        cause_tag, cause_note = _infer_cause_honestly(
            correct_n=stats["correct"],
            wrong_n=stats["wrong"],
            high_conf_wrong=stats["high_conf_wrong"],
            repeat_count=(2 if cid in repeated_mistakes else stats["wrong"]),
        )
        finding = {
            "concept_id": cid,
            "subject": stats["subject"],
            "chapter": stats["chapter"],
            "correct": stats["correct"],
            "wrong": stats["wrong"],
            "blank": stats["blank"],
            "high_conf_wrong": stats["high_conf_wrong"],
            "cause_status": cause_tag,
            "cause_note": cause_note,
            "evidence_sufficient": (stats["correct"] + stats["wrong"]) >= 2,
        }
        concept_findings.append(finding)
        if stats["wrong"] > 0:
            recommendations.append(
                {
                    "concept_id": cid,
                    "subject": stats["subject"],
                    "priority": "high" if (stats["high_conf_wrong"] or cid in repeated_mistakes) else "medium",
                    "cause_status": cause_tag,
                    "workflow": [
                        f"/map/?q={cid}",
                        f"/brain/?concept={cid}",
                        "/review/",
                        "/practice/",
                        "/planner/",
                    ],
                    "action": (
                        "Review lesson & misconception → guided practice → fresh independent retest → "
                        "delayed retention check → planner priority updated automatically."
                    ),
                }
            )

    attempted = correct_n + wrong_n
    elapsed_wall = max(0, int((min(now_ts, session.expires_at) - session.started_at).total_seconds()))
    subject_rows = {}
    for s, d in by_subject.items():
        s_att = d["correct"] + d["wrong"]
        subject_rows[s] = {
            **d,
            "accuracy_pct": round(100.0 * d["correct"] / s_att, 1) if s_att else 0.0,
            "wall_seconds": int((session.subject_seconds or {}).get(s, d["seconds"])),
        }

    covered_concepts = set(by_concept.keys())
    coverage_gaps = {
        "concepts_tested": len(covered_concepts),
        "shortfalls": dict(session.shortfalls or {}),
        "note": "Only tested concepts provide evidence in this mock; untested syllabus chapters remain unknown.",
    }

    try:
        from intelligence.historical_learning import get_aggregate_format_distribution

        hist_fmt_ref = get_aggregate_format_distribution()
    except Exception:
        hist_fmt_ref = {"available": False}

    # Build a concrete proposed daily plan update (student retains final schedule control!)
    plan_blocks = []
    for rec in recommendations[:5]:
        mins = 20 if rec["priority"] == "high" else 12
        plan_blocks.append(
            {
                "concept_id": rec["concept_id"],
                "subject": rec["subject"],
                "minutes": mins,
                "priority": rec["priority"],
                "reason": f"Missed in mock ({rec['cause_status']}); lesson → fresh retest → delayed retention.",
                "start_url": f"/brain/?concept={rec['concept_id']}",
            }
        )
    proposed_plan_update = {
        "total_minutes": sum(b["minutes"] for b in plan_blocks),
        "requires_student_confirmation": True,
        "blocks": plan_blocks,
        "next_url": plan_blocks[0]["start_url"] if plan_blocks else "/practice/",
        "summary": (
            f"Proposed {sum(b['minutes'] for b in plan_blocks)} min corrective block covering "
            f"{len(plan_blocks)} priority concept(s) based on this mock. Open /planner/ to confirm or adjust."
            if plan_blocks
            else "No misses recorded in this mock — continue planned syllabus & delayed retention checks."
        ),
    }

    snapshot = {
        "public_id": str(session.public_id),
        "title": session.title,
        "mode_kind": session.mode_kind,
        "workspace": session.workspace,
        "state": final_state,
        "submission_reason": reason,
        "provisional_rules": session.provisional_rules,
        "is_historical": session.is_historical,
        "total_questions": len(items),
        "total_score": total_score,
        "max_score": len(items) * mc,
        "correct": correct_n,
        "wrong": wrong_n,
        "blank": blank_n,
        "dropped": dropped_n,
        "negative_marks": negative_marks,
        "accuracy_pct": round(100.0 * correct_n / attempted, 1) if attempted else 0.0,
        "elapsed_seconds": elapsed_wall,
        "tracked_item_seconds": total_item_seconds,
        "by_subject": subject_rows,
        "by_chapter": dict(by_chapter),
        "by_difficulty": dict(by_difficulty),
        "by_format": dict(by_format),
        "by_confidence": dict(by_confidence),
        "high_confidence_wrong": high_conf_wrong_items,
        "repeated_mistakes": repeated_mistakes,
        "mistakes_created": mistakes_created,
        "evidence_sufficiency": (
            "sufficient_sample" if attempted >= 30 else ("moderate_sample" if attempted >= 10 else "low_sample")
        ),
        "coverage_gaps": coverage_gaps,
        "concept_findings": concept_findings[:40],
        "recommendations": recommendations[:12],
        "proposed_plan_update": proposed_plan_update,
        "review_items": review_items,
        "historical_format_reference": hist_fmt_ref,
        "disclaimer": (
            "Scores reflect this specific mock under provisional rules — not a guaranteed NEET 2027 score or rank. "
            "Original Orbit questions are NOT authentic historical examination papers."
            if not session.is_historical
            else "Scores reflect verified historical session rules."
        ),
    }

    session.state = final_state
    session.submitted_at = now_ts
    session.submission_reason = reason
    session.result_snapshot = snapshot
    session.concept_findings = concept_findings[:40]
    session.recommendations = recommendations[:12]
    session.save(
        update_fields=[
            "state",
            "submitted_at",
            "submission_reason",
            "result_snapshot",
            "concept_findings",
            "recommendations",
        ]
    )
    return snapshot


def mock_hub_context(user, workspace: str) -> dict[str, Any]:
    """Assemble launch hub data: supply audit, history, chapters & official rule notice."""
    exposed = exposed_families_for(user, workspace)
    supply = audit_consecutive_mock_supply(workspace, excluded_families=exposed)
    sessions = list(
        MockExamSession.objects.filter(user=user, workspace=workspace)
        .select_related("blueprint")
        .order_by("-started_at")[:25]
    )
    chapters = list(
        _base_question_qs(workspace)
        .values_list("concept__subject", "concept__chapter")
        .distinct()
        .order_by("concept__subject", "concept__chapter")
    )
    try:
        from intelligence.historical_learning import get_aggregate_format_distribution

        hist_fmt_ref = get_aggregate_format_distribution()
    except Exception:
        hist_fmt_ref = {"available": False}
    return {
        "supply": supply,
        "sessions": sessions,
        "chapters": chapters,
        "blueprints": MOCK_BLUEPRINTS,
        "confidence_levels": CONFIDENCE_LEVELS,
        "historical_format_reference": hist_fmt_ref,
        "official_rule_notice": (
            "NEET (UG) 2027 official information bulletin has not yet been published on nta.ac.in / neet.nta.nic.in. "
            "Full-length mock rules (180 MCQs: 45 Physics, 45 Chemistry, 90 Biology; 180 min; +4/-1/0) are provisional."
        ),
        "historical_eligible_count": 0,
    }
