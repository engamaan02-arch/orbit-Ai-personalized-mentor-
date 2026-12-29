"""Phase 51G — Historical PYQ Integration, Eligibility Gates & Exam Mode Engine.

Connects Orbit's existing historical analytics (intelligence/historical_learning.py)
with Practice, Progression, Planner, Revision, and Held-Out Exam Validation WITHOUT:
- rebuilding the existing 18-PDF / 2,959-question corpus,
- exposing rights-unverified or unkeyed OCR records as playable questions,
- treating compilation/coaching keys as official NTA/CBSE final keys,
- allowing held-out sessions to leak into guided practice,
- counting duplicate booklet variants as independent questions,
- inflating future NEET 2027 prediction claims, or
- incurring any external AI expenditure (INR 0).
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

from study.models import Attempt, Mistake, Question

from . import historical_learning as hl

# Strict key authority separation
KEY_AUTHORITY_TIERS = (
    "official_final",
    "official_revised",
    "coaching_unverified",
    "compilation_unverified",
    "missing",
)
PLAYABLE_KEY_AUTHORITIES = frozenset({"official_final", "official_revised"})

# Canonical 10-step adaptive learning progression (prevents pure PYQ memorization!)
PYQ_PROGRESSION_STAGES = (
    "concept_explanation",
    "foundational_original",
    "guided_practice",
    "independent_original",
    "eligible_historical_pyq",
    "misconception_analysis",
    "fresh_independent_retest",
    "delayed_retention",
    "mixed_concept_application",
    "mock_examination",
)

# Historical examination scoring rules — strictly separate from provisional NEET 2027 rules!
HISTORICAL_EXAM_RULES: dict[str, dict[str, Any]] = {
    "2012_mains": {"expected_slots": 120, "duration_minutes": 180, "correct": 4, "wrong": -1, "blank": 0, "rule_status": "historical_verified_format"},
    "2013_2020": {"expected_slots": 180, "duration_minutes": 180, "correct": 4, "wrong": -1, "blank": 0, "rule_status": "historical_verified_format"},
    "2021_2024": {"expected_slots": 200, "to_attempt": 180, "duration_minutes": 200, "correct": 4, "wrong": -1, "blank": 0, "rule_status": "historical_verified_format"},
    "2025_plus": {"expected_slots": 180, "duration_minutes": 180, "correct": 4, "wrong": -1, "blank": 0, "rule_status": "historical_provisional"},
}

MAX_HISTORICAL_PLANNER_WEIGHT = 0.15


@dataclass(frozen=True)
class PYQEligibilityResult:
    playable: bool
    status: str  # playable | analytics_only | quarantined
    reasons: tuple[str, ...]
    key_authority: str
    rights_verified: bool
    session_id: str
    booklet_group: str
    year: int | None


def _parse_notes(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


def extract_pyq_metadata(q: Question) -> dict[str, Any]:
    """Read structured historical provenance from Question + notes + AcademicSource."""
    notes = _parse_notes(getattr(q, "notes", ""))
    src = getattr(q, "reference", None)
    return {
        "question_id": q.pk,
        "code": q.code,
        "concept_id": q.concept_id,
        "secondary_concepts": list(q.secondary.values_list("code", flat=True)) if q.pk else [],
        "year": notes.get("exam_year") or (src.year if src else None),
        "session_id": str(notes.get("session_id") or ""),
        "booklet_code": str(notes.get("booklet_code") or ""),
        "booklet_group": str(notes.get("booklet_group") or q.family or q.code),
        "duplicate_of": notes.get("duplicate_of"),
        "original_question_number": notes.get("original_q_no"),
        "format": notes.get("question_format") or q.kind or "conceptual",
        "difficulty_estimate": q.difficulty,
        "cognitive_skill": q.skill or "",
        "key_authority": str(notes.get("key_authority") or "missing"),
        "diagram_dependent": bool(q.diagram or notes.get("diagram_dependent")),
        "syllabus_relevance": str(notes.get("syllabus_relevance") or "current_provisional"),
        "extraction_confidence": notes.get("extraction_confidence"),
        "rights_verified": bool(
            src and src.verified and src.can_import and src.can_store and src.can_redistribute
        ),
        "source_category": src.category if src else "",
        "review_state": q.state,
    }


def check_pyq_eligibility(q: Question) -> PYQEligibilityResult:
    """Strictly determine whether a historical question is playable vs analytics-only."""
    meta = extract_pyq_metadata(q)
    reasons: list[str] = []

    if q.state in ("Rejected", "Quarantined", "Invalidated"):
        reasons.append(f"state_{q.state.lower()}")
    if meta["source_category"] not in ("Historical", "PYQ", "Official paper"):
        reasons.append("not_historical_source")
    if not meta["rights_verified"]:
        reasons.append("rights_unverified_analytics_only")
    if meta["key_authority"] not in PLAYABLE_KEY_AUTHORITIES:
        reasons.append(f"key_authority_{meta['key_authority']}")
    if meta["duplicate_of"]:
        reasons.append("duplicate_booklet_variant")

    if "state_rejected" in reasons or "state_quarantined" in reasons or "state_invalidated" in reasons:
        return PYQEligibilityResult(
            False, "quarantined", tuple(reasons), meta["key_authority"],
            meta["rights_verified"], meta["session_id"], meta["booklet_group"], meta["year"],
        )
    if reasons:
        return PYQEligibilityResult(
            False, "analytics_only", tuple(reasons), meta["key_authority"],
            meta["rights_verified"], meta["session_id"], meta["booklet_group"], meta["year"],
        )
    return PYQEligibilityResult(
        True, "playable", (), meta["key_authority"],
        meta["rights_verified"], meta["session_id"], meta["booklet_group"], meta["year"],
    )


def select_pyq_practice(
    user,
    workspace: str,
    *,
    concept_id: str | None = None,
    subject: str | None = None,
    year: int | None = None,
    session_id: str | None = None,
    mode: str = "unattempted",  # unattempted | incorrect | mixed
    limit: int = 10,
    held_out_sessions: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Select eligible historical PYQs with strict rights, key, dedup, and holdout guards."""
    qs = Question.objects.select_related("concept", "reference").filter(
        reference__category__in=("Historical", "PYQ", "Official paper"),
        demo=False,
    ).exclude(state__in=("Rejected", "Invalidated"))
    if concept_id:
        qs = qs.filter(concept_id=concept_id)
    if subject:
        qs = qs.filter(concept__subject=subject)

    attempted_ids = set(
        Attempt.objects.filter(user=user, workspace=workspace, submitted__isnull=False)
        .values_list("question_id", flat=True)
    )
    wrong_ids = set(
        Attempt.objects.filter(user=user, workspace=workspace, submitted__isnull=False, correct=False)
        .values_list("question_id", flat=True)
    )

    seen_booklet_groups: set[str] = set()
    blocked_summary: Counter[str] = Counter()
    selected: list[dict[str, Any]] = []

    for q in qs.order_by("id"):
        elig = check_pyq_eligibility(q)
        if not elig.playable:
            for r in elig.reasons:
                blocked_summary[r] += 1
            continue
        if year is not None and elig.year != year:
            continue
        if session_id is not None and elig.session_id != session_id:
            continue
        # Holdout barrier: NEVER leak held-out exam sessions into guided/practice pools!
        if elig.session_id and elig.session_id in held_out_sessions:
            blocked_summary["held_out_session_protected"] += 1
            continue
        # Deduplicate equivalent reordered booklet variants (e.g., 2020 E1 vs G1)
        dedup_key = f"{elig.session_id}:{elig.booklet_group}"
        if dedup_key in seen_booklet_groups:
            blocked_summary["duplicate_booklet_variant_deduped"] += 1
            continue
        if mode == "unattempted" and q.pk in attempted_ids:
            continue
        if mode == "incorrect" and q.pk not in wrong_ids:
            continue
        seen_booklet_groups.add(dedup_key)
        meta = extract_pyq_metadata(q)
        selected.append(
            {
                "question_id": q.pk,
                "code": q.code,
                "stem": q.stem,
                "concept_id": q.concept_id,
                "subject": q.concept.subject,
                "year": meta["year"],
                "session_id": meta["session_id"],
                "booklet_code": meta["booklet_code"],
                "original_q_no": meta["original_question_number"],
                "key_authority": meta["key_authority"],
                "rights_verified": True,
                "provenance_badge": f"NEET {meta['year']} · {meta['session_id']} ({meta['key_authority']})",
            }
        )
        if len(selected) >= max(1, min(50, limit)):
            break

    return {
        "status": "ok" if selected else "none_eligible",
        "items": selected,
        "count": len(selected),
        "blocked_reasons": dict(blocked_summary),
        "held_out_enforced": bool(held_out_sessions),
    }


def evaluate_full_paper_eligibility(
    *,
    session_id: str,
    expected_slots: int,
    records: list[Question],
    cancelled: bool = False,
    min_completeness_ratio: float = 1.0,
) -> dict[str, Any]:
    """Require 100% complete questions, options, diagrams & official keys for authentic exam mode."""
    blockers: list[str] = []
    if cancelled:
        blockers.append("cancelled_session_not_valid_exam")
    if expected_slots <= 0:
        blockers.append("invalid_expected_slots")

    unique_groups: set[str] = set()
    playable_count = 0
    official_keyed = 0
    rights_ok = 0
    missing_options = 0
    missing_diagrams = 0
    for q in records:
        elig = check_pyq_eligibility(q)
        grp = f"{elig.session_id}:{elig.booklet_group}"
        if grp in unique_groups:
            continue
        unique_groups.add(grp)
        notes = _parse_notes(getattr(q, "notes", ""))
        opts = q.options if isinstance(q.options, list) else []
        if len(opts) != 4 or any(not str(o).strip() for o in opts):
            missing_options += 1
        if notes.get("diagram_dependent") and not (q.diagram or "").strip():
            missing_diagrams += 1
        if elig.rights_verified:
            rights_ok += 1
        if elig.key_authority in PLAYABLE_KEY_AUTHORITIES:
            official_keyed += 1
        if elig.playable:
            playable_count += 1

    unique_count = len(unique_groups)
    completeness = unique_count / max(1, expected_slots)
    if completeness < min_completeness_ratio or unique_count < expected_slots:
        blockers.append(f"incomplete_extraction_{unique_count}_of_{expected_slots}")
    if missing_options:
        blockers.append(f"missing_options_{missing_options}")
    if missing_diagrams:
        blockers.append(f"missing_diagrams_{missing_diagrams}")
    if official_keyed < unique_count or unique_count == 0:
        blockers.append(f"unverified_keys_{official_keyed}_of_{unique_count}")
    if rights_ok < unique_count or unique_count == 0:
        blockers.append(f"unverified_rights_{rights_ok}_of_{unique_count}")

    can_run_full_exam = len(blockers) == 0
    return {
        "session_id": session_id,
        "can_run_full_exam": can_run_full_exam,
        "mode_label": (
            "Complete verified historical exam"
            if can_run_full_exam
            else "Partial historical practice (not a complete authentic exam)"
        ),
        "unique_questions": unique_count,
        "expected_slots": expected_slots,
        "completeness_pct": round(completeness * 100, 1),
        "official_keyed": official_keyed,
        "rights_verified_count": rights_ok,
        "missing_options": missing_options,
        "missing_diagrams": missing_diagrams,
        "playable_count": playable_count,
        "blockers": blockers,
    }


def score_historical_attempt(
    questions: list[Question],
    responses: dict[int, int | None],
    *,
    marking_correct: int = 4,
    marking_wrong: int = -1,
    marking_blank: int = 0,
) -> dict[str, Any]:
    """Score a historical simulation cleanly, honoring dropped & multiple-correct official keys."""
    total_score = 0
    correct_n = wrong_n = blank_n = dropped_n = 0
    by_subject: dict[str, dict[str, int]] = defaultdict(
        lambda: {"score": 0, "correct": 0, "wrong": 0, "blank": 0, "dropped": 0}
    )
    weak_concepts: Counter[str] = Counter()

    for q in questions:
        subj = q.concept.subject
        notes = _parse_notes(getattr(q, "notes", ""))
        if notes.get("dropped"):
            dropped_n += 1
            by_subject[subj]["dropped"] += 1
            total_score += marking_correct
            by_subject[subj]["score"] += marking_correct
            continue
        accepted_keys = notes.get("accepted_keys")
        valid_keys = (
            {int(k) for k in accepted_keys if isinstance(k, int) and 0 <= k <= 3}
            if isinstance(accepted_keys, list) and accepted_keys
            else {q.key}
        )
        ans = responses.get(q.pk)
        if ans is None:
            blank_n += 1
            by_subject[subj]["blank"] += 1
            total_score += marking_blank
            by_subject[subj]["score"] += marking_blank
        elif ans in valid_keys:
            correct_n += 1
            by_subject[subj]["correct"] += 1
            total_score += marking_correct
            by_subject[subj]["score"] += marking_correct
        else:
            wrong_n += 1
            by_subject[subj]["wrong"] += 1
            total_score += marking_wrong
            by_subject[subj]["score"] += marking_wrong
            weak_concepts[q.concept_id] += 1

    attempted = correct_n + wrong_n
    return {
        "total_score": total_score,
        "max_score": len(questions) * marking_correct,
        "correct": correct_n,
        "wrong": wrong_n,
        "blank": blank_n,
        "dropped": dropped_n,
        "accuracy_pct": round(100.0 * correct_n / attempted, 1) if attempted else 0.0,
        "by_subject": dict(by_subject),
        "weak_concepts": [cid for cid, _ in weak_concepts.most_common()],
        "marking_rule": {"correct": marking_correct, "wrong": marking_wrong, "blank": marking_blank},
    }


def next_progression_stage(user, concept_id: str, workspace: str) -> dict[str, Any]:
    """Compute the student's current position in the 10-step adaptive learning progression."""
    attempts = list(
        Attempt.objects.filter(
            user=user,
            workspace=workspace,
            question__concept_id=concept_id,
            submitted__isnull=False,
        )
        .select_related("question", "question__reference")
        .order_by("submitted", "id")
    )
    has_guided = any(a.question.purpose == "Guided" for a in attempts)
    orig_indep = [a for a in attempts if a.independent and a.question.reference.category not in ("Historical", "PYQ", "Official paper")]
    pyq_att = [a for a in attempts if a.question.reference.category in ("Historical", "PYQ", "Official paper")]
    has_open_mistake = Mistake.objects.filter(
        origin__user=user,
        origin__workspace=workspace,
        origin__question__concept_id=concept_id,
        status__in=("Correction assigned", "Linked miss", "Reopened"),
    ).exists()
    has_retest_pass = any(a.question.purpose == "Retest" and a.independent and a.correct for a in attempts)
    has_retention_pass = any(a.question.purpose == "Retention" and a.independent and a.correct for a in attempts)

    if not attempts:
        stage = "concept_explanation"
        reason = "Start with concept explanation before attempting assessments."
    elif has_open_mistake and not has_retest_pass:
        # Even if a PYQ was wrong, require fresh INDEPENDENT original retest (anti-memorization!)
        stage = "fresh_independent_retest"
        reason = "Open mistake detected — schedule a fresh independent original retest (not a repeated PYQ)."
    elif not has_guided and not orig_indep:
        stage = "guided_practice"
        reason = "Complete guided practice to build foundational reasoning."
    elif not orig_indep:
        stage = "independent_original"
        reason = "Verify understanding with an unseen independent original question."
    elif not pyq_att:
        stage = "eligible_historical_pyq"
        reason = "Core original check complete — recommend eligible historical PYQs (if rights & keys verified)."
    elif not has_retention_pass:
        stage = "delayed_retention"
        reason = "Schedule a delayed retention check to verify learning beyond PYQ familiarity."
    else:
        stage = "mixed_concept_application"
        reason = "Independent transfer and retention observed — move to mixed-concept application / mocks."

    return {
        "concept_id": concept_id,
        "stage": stage,
        "stage_index": PYQ_PROGRESSION_STAGES.index(stage),
        "reason": reason,
        "distinction": {
            "original_independent_attempts": len(orig_indep),
            "historical_pyq_attempts": len(pyq_att),
            "pyq_memorization_guard": True,
        },
    }


def bounded_planner_historical_weight(concept_id: str) -> dict[str, Any]:
    """Return transparent capped historical priority weight (<= 0.15; never zeroes low-freq concepts!)."""
    prof = hl.get_concept_historical_profile(concept_id, authorized=True)
    obs = int(prof.get("observed_appearance_count") or 0)
    # Smooth capped scale: 0 obs still gets a minimum floor (>0), max strictly <= 0.15
    raw_norm = min(1.0, obs / 10.0)
    weight = round(min(MAX_HISTORICAL_PLANNER_WEIGHT, 0.03 + 0.12 * raw_norm), 4)
    return {
        "concept_id": concept_id,
        "historical_weight": weight,
        "cap": MAX_HISTORICAL_PLANNER_WEIGHT,
        "observed_appearance_count": obs,
        "zeroed_out": False,
        "disclaimer": "Descriptive historical weight only — not a NEET 2027 prediction.",
    }
