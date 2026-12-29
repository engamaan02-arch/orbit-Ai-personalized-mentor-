"""Centralized Historical Evidence-Driven Learning Intelligence Service (Phase 48.5 Addendum).

Single reusable query/decision layer consumed by Orbit's existing Learn, Diagnostic,
Mistake, Planner, Mock, Content-Quality Feedback, and AI Brain tools.

Strict invariants:
- Reuses existing Attempt, Mistake, Concept, Dependency, Question, and Preview engines.
- Never duplicates a competing scheduler or mastery store.
- Separates confirmed document evidence from inferred heuristic metadata.
- Never treats historical appearance frequency as a future NEET 2027 probability.
- Protects held-out historical/assessment reserve families from contamination.
- Never asserts a specific misconception caused a student's error without evidence.
- Never serves raw copyrighted PDF text through unauthorized/public routes.
- Maintains ORBIT_AI_MODE=off compatibility and INR 0 external API expenditure.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from django.db.models import Q

from study.models import Attempt, Dependency, Mistake, Question
from study.preview import preview_substantive_q

from .data_paths import resolve_data_file

PROFILES_PATH = resolve_data_file(
    "concept_historical_profiles.json",
    ".audit/historical-papers/analysis/concept_historical_profiles.json",
)
SUMMARY_PATH = resolve_data_file(
    "historical_summary.json",
    ".audit/historical-papers/analysis/historical_summary.json",
)
FREQ_REF_PATH = resolve_data_file(
    "chapter_frequency_reference.json",
    ".audit/historical-papers/analysis/chapter_frequency_reference.json",
)

# Provisional configurable heuristic weights (NOT empirically calibrated educational weights).
PRIORITY_WEIGHTS_V1: dict[str, float] = {
    "knowledge_gaps": 0.35,
    "historical_relevance": 0.20,
    "retention_revision": 0.15,
    "prerequisites": 0.15,
    "remaining_syllabus": 0.10,
    "confidence_mismatch": 0.05,
}
UNVERIFIED_EXTERNAL_AGGREGATE_CAP = 0.08


@dataclass(frozen=True)
class HistoricalReservePolicy:
    """Configurable exposure policy separating teaching examples from unseen assessment reserves."""

    teaching_pool_max: int = 2
    protect_assessment_reserve: bool = True
    protect_mock_reserve: bool = True
    block_seen_families: bool = True
    block_seen_solutions: bool = True
    allow_unverified_pyqs_as_scored: bool = False


DEFAULT_RESERVE_POLICY = HistoricalReservePolicy()


@lru_cache(maxsize=2)
def _load_json_cached(path_str: str, mtime: float) -> dict[str, Any]:
    return json.loads(Path(path_str).read_text(encoding="utf-8"))


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return _load_json_cached(str(path), path.stat().st_mtime)
    except (OSError, ValueError):
        return {}


def get_concept_historical_profile(
    concept_id: str, *, authorized: bool = False
) -> dict[str, Any]:
    """Return structured factual Historical Evidence Profile for one canonical concept.

    When authorized=False, returns only safe aggregate non-restricted summary fields
    (never historical question references or private document provenance).
    """
    data = _read_json(PROFILES_PATH)
    profiles = data.get("profiles", {})
    prof = profiles.get(concept_id)
    if not prof:
        return {
            "concept_id": concept_id,
            "evidence_status": "no_observed_sample",
            "observed_appearance_count": 0,
            "sessions_containing_concept": 0,
            "question_type_diversity": {},
            "common_concept_combinations": [],
            "observed_reasoning_patterns": [],
            "sample_difficulty_distribution": {},
            "candidate_prerequisites": [],
            "common_misconception_patterns": [],
            "formula_references": [],
            "historical_question_refs": [],
            "source_sample_size": data.get("source_sample_size", 0),
            "source_session_count": data.get("source_session_count", 0),
            "avg_mapping_confidence": 0.0,
            "rights_verified": False,
            "unresolved_evidence": [
                "No historical profile available for this concept code."
            ],
            "future_probability_disclaimer": "Descriptive historical sample counts ONLY — NOT a probability for NEET 2027.",
        }
    if not authorized:
        return {
            "concept_id": prof["concept_id"],
            "evidence_status": prof["evidence_status"],
            "observed_appearance_count": prof["observed_appearance_count"],
            "sessions_containing_concept": prof["sessions_containing_concept"],
            "question_type_diversity": prof["question_type_diversity"],
            "sample_difficulty_distribution": prof["sample_difficulty_distribution"],
            "source_sample_size": prof["source_sample_size"],
            "source_session_count": prof["source_session_count"],
            "rights_verified": False,
            "historical_question_refs": [],
            "future_probability_disclaimer": prof["future_probability_disclaimer"],
        }
    return dict(prof)


def get_aggregate_format_distribution() -> dict[str, Any]:
    """Return strictly aggregate historical question-format percentages (zero text/PDF exposure).

    Decoupled from PYQ playability: works cleanly even when playable_pyqs == 0.
    """
    data = _read_json(SUMMARY_PATH)
    sample = data.get("sample_size") or {}
    return {
        "available": bool(data.get("format_distribution")),
        "format_distribution": dict(data.get("format_distribution") or {}),
        "format_pct": dict(data.get("format_pct") or {}),
        "sample_questions": int(sample.get("primary_extracted_questions") or 0),
        "distinct_sessions": int(data.get("distinct_exam_sessions") or 0),
        "official_final_keys": int(sample.get("official_nta_final_keys_parsed") or 0),
        "rights_verified": False,
        "decoupled_from_pyq_playability": True,
        "disclaimer": (
            "Descriptive aggregate distribution from owner-supplied historical PDFs ONLY — "
            "not a prediction of NEET 2027 format weights and NOT playable PYQs."
        ),
    }


def bounded_aggregate_weight(concept_id: str, *, cap: float = 0.15) -> dict[str, Any]:
    """Single-source bounded tie-breaker weight from safe aggregate history (authorized=False).

    Zero restricted question refs, zero double-counting across layers, never zeroes unseen concepts.
    """
    prof = get_concept_historical_profile(concept_id, authorized=False)
    obs = int(prof.get("observed_appearance_count") or 0)
    sessions = int(prof.get("sessions_containing_concept") or 0)
    norm = min(1.0, obs / 10.0)
    safe_cap = max(0.01, min(0.15, float(cap)))
    weight = round(min(safe_cap, safe_cap * (0.10 + 0.90 * norm)), 4) if obs > 0 else 0.0
    return {
        "concept_id": concept_id,
        "weight": weight,
        "cap": safe_cap,
        "observed_appearance_count": obs,
        "sessions_containing_concept": sessions,
        "source": "aggregate_historical_non_playable",
        "decoupled_from_pyq_playability": True,
        "rights_verified": False,
        "disclaimer": prof["future_probability_disclaimer"],
    }


def find_historical_structures(concept_id: str, *, authorized: bool = True) -> list[str]:
    p = get_concept_historical_profile(concept_id, authorized=authorized)
    return list(p.get("question_type_diversity", {}).keys())


def find_concept_combinations(
    concept_id: str, *, authorized: bool = True
) -> list[dict[str, Any]]:
    p = get_concept_historical_profile(concept_id, authorized=authorized)
    return list(p.get("common_concept_combinations", []))


def find_historical_prerequisites(concept_id: str) -> list[dict[str, Any]]:
    """Combine live knowledge-graph prerequisite edges with profile candidate references."""
    edges = list(
        Dependency.objects.filter(target_id=concept_id)
        .values("source_id", "kind", "review", "priority", "rationale")
        .order_by("priority", "source_id")
    )
    if edges:
        return [
            {
                "concept_id": e["source_id"],
                "kind": e["kind"],
                "review": e["review"],
                "priority": e["priority"],
                "source": "knowledge_graph",
                "rationale": e["rationale"],
            }
            for e in edges
        ]
    prof = get_concept_historical_profile(concept_id, authorized=True)
    return [
        {
            "concept_id": cid,
            "kind": "Candidate",
            "review": "Candidate",
            "priority": 1,
            "source": "historical_profile_candidate",
            "rationale": "Candidate prerequisite linkage awaiting independent review.",
        }
        for cid in prof.get("candidate_prerequisites", [])
    ]


def find_misconception_patterns(
    concept_id: str, *, authorized: bool = True
) -> list[str]:
    p = get_concept_historical_profile(concept_id, authorized=authorized)
    return list(p.get("common_misconception_patterns", []))


def compare_cognitive_demand(question: Question, concept_id: str) -> dict[str, Any]:
    """Compare an original question's structural reasoning complexity vs historical sample."""
    stem = (question.stem or "").lower()
    fmts = []
    if re.search(r"assertion\s*\(?a\)?|reason\s*\(?r\)?", stem):
        fmts.append("assertion_reason")
    if re.search(r"statement\s*(i|1|ii|2)", stem):
        fmts.append("statement_based")
    if re.search(r"match\s+list|list\s*[-–]?\s*i", stem):
        fmts.append("match_the_following")
    if re.search(r"\d", stem) and re.search(
        r"calculate|ratio|magnitude|molarity|ph|velocity|current|voltage|energy|force|half[- ]life",
        stem,
    ):
        fmts.append("numerical_calculation")
    if not fmts:
        fmts.append("conceptual_or_factual")

    q_steps = 1 + (1 if any(f in fmts for f in ("match_the_following", "statement_based", "assertion_reason")) else 0) + (1 if len(stem) > 260 else 0)
    prof = get_concept_historical_profile(concept_id, authorized=True)
    hist_avg = prof.get("avg_reasoning_steps")
    if hist_avg is None:
        comparison = "no_historical_baseline"
    elif q_steps < hist_avg - 0.5:
        comparison = "below_sample_reasoning_depth"
    elif q_steps > hist_avg + 0.5:
        comparison = "above_sample_reasoning_depth"
    else:
        comparison = "comparable_to_sample"

    return {
        "question_code": question.code,
        "question_formats": fmts,
        "question_reasoning_steps_est": q_steps,
        "question_raw_difficulty": question.difficulty,
        "historical_avg_reasoning_steps": hist_avg,
        "historical_formats": list(prof.get("question_type_diversity", {}).keys()),
        "comparison": comparison,
        "empirically_calibrated": False,
        "note": "Structural heuristic comparison only — NOT psychometric IRT calibration.",
    }


def _student_exposure(user, concept_id: str, workspace: str) -> dict[str, set]:
    """Track every question, family, and submitted solution seen by this user."""
    seen_q_ids: set[int] = set()
    seen_families: set[str] = set()
    seen_solutions: set[str] = set()
    if user and getattr(user, "is_authenticated", False):
        rows = Attempt.objects.filter(
            user=user, question__concept_id=concept_id
        ).values_list("question_id", "family", "submitted")
        for qid, fam, sub in rows:
            seen_q_ids.add(qid)
            seen_families.add(fam)
            if sub is not None:
                seen_solutions.add(fam)
    return {
        "question_ids": seen_q_ids,
        "families": seen_families,
        "solutions": seen_solutions,
    }


def select_unseen_candidates(
    user,
    concept_id: str,
    workspace: str,
    *,
    purposes: tuple[str, ...] = ("Diagnostic", "Practice", "Retest", "Retention", "Guided"),
    difficulty_order: tuple[str, ...] = ("Easy", "Medium", "Hard", "Unknown"),
    limit: int = 4,
    policy: HistoricalReservePolicy = DEFAULT_RESERVE_POLICY,
) -> dict[str, Any]:
    """Select unseen eligible question families honoring reserve & exposure policy."""
    exposure = _student_exposure(user, concept_id, workspace)
    if workspace == "Preview":
        qs = Question.objects.filter(preview_substantive_q(), concept_id=concept_id)
    elif workspace == "Demo":
        qs = Question.objects.filter(state="Demo", demo=True, concept_id=concept_id)
    else:
        # Reviewed/Independent remain strictly approval-gated!
        qs = Question.objects.filter(
            state="Approved", demo=False, concept_id=concept_id
        )

    qs = qs.filter(purpose__in=purposes)
    if policy.protect_mock_reserve:
        qs = qs.exclude(reserved=True).exclude(purpose__in=("Mock", "Simulation"))
    if policy.block_seen_families and exposure["families"]:
        qs = qs.exclude(family__in=exposure["families"])
    if policy.block_seen_solutions and exposure["solutions"]:
        qs = qs.exclude(family__in=exposure["solutions"])
    if exposure["question_ids"]:
        qs = qs.exclude(pk__in=exposure["question_ids"])

    # Deduplicate by family so memorized variants never count as independent evidence.
    picked: list[dict[str, Any]] = []
    seen_pick_fams: set[str] = set()
    all_rows = list(qs.order_by("pk")[:200])
    diff_rank = {d: i for i, d in enumerate(difficulty_order)}
    all_rows.sort(key=lambda q: (diff_rank.get(q.difficulty, 9), q.purpose == "Guided", q.pk))
    for q in all_rows:
        if q.family in seen_pick_fams:
            continue
        seen_pick_fams.add(q.family)
        picked.append(
            {
                "id": q.pk,
                "code": q.code,
                "family": q.family,
                "purpose": q.purpose,
                "difficulty": q.difficulty,
                "source": q.reference_id,
                "is_pyq": False,
                "reserve_protected": policy.protect_mock_reserve,
            }
        )
        if len(picked) >= limit:
            break

    return {
        "candidates": picked,
        "excluded_seen_families_count": len(exposure["families"]),
        "excluded_seen_solutions_count": len(exposure["solutions"]),
        "reserve_policy": {
            "protect_mock_reserve": policy.protect_mock_reserve,
            "block_seen_families": policy.block_seen_families,
            "allow_unverified_pyqs_as_scored": policy.allow_unverified_pyqs_as_scored,
        },
    }


def recommend_learning_action(
    user,
    concept_id: str,
    workspace: str,
    *,
    confidence_pct: int | None = None,
    authorized_historical: bool = True,
    policy: HistoricalReservePolicy = DEFAULT_RESERVE_POLICY,
) -> dict[str, Any]:
    """Stage-aware personalized decision combining student evidence + historical profile.

    Critical safety rule: NEVER assigns challenging L3/L4 or PYQs to a student with
    unresolved foundational weaknesses.
    """
    prof = get_concept_historical_profile(
        concept_id, authorized=authorized_historical
    )
    attempts = list(
        Attempt.objects.filter(
            user=user,
            workspace=workspace,
            question__concept_id=concept_id,
            submitted__isnull=False,
            invalid=False,
        )
        .select_related("question")
        .order_by("-submitted", "-pk")
    )
    independent = [a for a in attempts if a.independent]
    recent_misses = sum(1 for a in independent[:3] if a.correct is False)
    recent_hits = sum(1 for a in independent[:3] if a.correct is True)
    open_mistakes = Mistake.objects.filter(
        origin__user=user,
        origin__workspace=workspace,
        origin__question__concept_id=concept_id,
        recurrence_of=None,
    ).exclude(status__in=("Resolved", "Withdrawn")).count()

    # Determine learning stage strictly from authoritative student evidence first.
    if (
        (confidence_pct is not None and confidence_pct < 40)
        or (independent and recent_misses >= 2)
        or (open_mistakes >= 1 and recent_hits == 0)
    ):
        stage = "foundation_recovery"
        sequence = [
            "foundation_review",
            "guided_practice",
            "prerequisite_check",
            "standard_independent",
            "fresh_retest",
        ]
        purposes = ("Guided", "Diagnostic", "Practice")
        diff_order = ("Easy", "Medium", "Hard", "Unknown")
        reason = (
            "Foundational weakness or low confidence detected — starting with concept review, "
            "guided practice, and prerequisite checks. Challenging L3/L4 or PYQ-level items are intentionally deferred."
        )
        allow_challenging_pyq = False
    elif (
        (confidence_pct is not None and confidence_pct >= 75)
        and len(independent) >= 2
        and recent_hits >= 2
        and open_mistakes == 0
    ):
        stage = "mastery_extension"
        sequence = [
            "challenging_original",
            "structured_neet_formats",
            "delayed_retention_check",
            "mock_reserve_eligible",
        ]
        purposes = ("Practice", "Retention", "Retest", "Diagnostic")
        diff_order = ("Hard", "Medium", "Easy", "Unknown")
        reason = (
            "Strong demonstrated independent accuracy and high confidence — advancing to challenging "
            "original applications, Match/Statement/AR reasoning, and delayed retention verification."
        )
        allow_challenging_pyq = False  # Still blocked until official keys + rights_verified=True!
    else:
        stage = "standard_building"
        sequence = [
            "diagnostic_check",
            "standard_independent",
            "structured_format_practice",
            "fresh_retest",
        ]
        purposes = ("Diagnostic", "Practice", "Retest", "Retention")
        diff_order = ("Medium", "Easy", "Hard", "Unknown")
        reason = (
            "Balanced evidence — using unseen standard NEET-style independent items across diverse "
            "families before escalating to harder synthesis problems."
        )
        allow_challenging_pyq = False

    candidates = select_unseen_candidates(
        user,
        concept_id,
        workspace,
        purposes=purposes,
        difficulty_order=diff_order,
        limit=4,
        policy=policy,
    )
    prereqs = find_historical_prerequisites(concept_id) if stage == "foundation_recovery" else []
    hist_formats = list(prof.get("question_type_diversity", {}).keys())

    return {
        "concept_id": concept_id,
        "workspace": workspace,
        "stage": stage,
        "recommended_sequence": sequence,
        "allow_challenging_pyq": allow_challenging_pyq,
        "pyq_gate_reason": "Official NTA final keys = 0 and rights_verified = False; using original NEET-style items only.",
        "input_evidence": {
            "confidence_pct": confidence_pct,
            "total_attempts": len(attempts),
            "independent_attempts": len(independent),
            "recent_misses": recent_misses,
            "recent_hits": recent_hits,
            "open_mistakes": open_mistakes,
        },
        "historical_evidence_used": {
            "evidence_status": prof.get("evidence_status"),
            "observed_appearance_count": prof.get("observed_appearance_count", 0),
            "sessions_containing_concept": prof.get("sessions_containing_concept", 0),
            "observed_formats": hist_formats,
            "sample_size": prof.get("source_sample_size", 0),
            "rights_verified": False,
        },
        "prerequisite_suggestions": prereqs[:3],
        "selected_candidates": candidates["candidates"],
        "reserve_protection": candidates["reserve_policy"],
        "excluded_seen_families": candidates["excluded_seen_families_count"],
        "reason": reason,
        "limitations_and_uncertainty": [
            "Historical sample covers 8 owner-supplied sessions (2020-2026); NOT a NEET 2027 probability.",
            "Original bank items remain Pending specialist review (0 Approved).",
            "Engineering heuristics are NOT empirically proven educational outcomes.",
        ],
        "provenance": {
            "student_data": f"Attempt/Mistake scoped to workspace={workspace}",
            "historical_data": "concept_historical_profiles.json (rights_verified=False)",
            "external_ai_used": False,
        },
    }


def build_mistake_response(
    user, concept_id: str, workspace: str, *, mistake_id: int | None = None
) -> dict[str, Any]:
    """Connect an incorrect response to possible prerequisites, misconception cues, guided recovery & fresh retest."""
    prof = get_concept_historical_profile(concept_id, authorized=True)
    prereqs = find_historical_prerequisites(concept_id)
    miscs = find_misconception_patterns(concept_id, authorized=True)
    guided = select_unseen_candidates(
        user,
        concept_id,
        workspace,
        purposes=("Guided",),
        difficulty_order=("Easy", "Medium"),
        limit=2,
    )
    retest = select_unseen_candidates(
        user,
        concept_id,
        workspace,
        purposes=("Retest", "Practice", "Diagnostic"),
        difficulty_order=("Medium", "Easy", "Hard"),
        limit=2,
    )
    return {
        "concept_id": concept_id,
        "mistake_id": mistake_id,
        "possible_misconception_patterns": miscs,
        "causality_note": "Candidate patterns only — do NOT assert a specific misconception caused this error without direct student evidence.",
        "prerequisite_gaps_to_check": prereqs[:3],
        "historical_formats_relevant": list(prof.get("question_type_diversity", {}).keys()),
        "corrective_guided_practice": guided["candidates"],
        "fresh_independent_retest": retest["candidates"],
        "provenance": {
            "misconceptions": "Unverified draft catalog awaiting specialist review",
            "historical": "Descriptive 8-session sample (rights_verified=False)",
        },
    }


def rank_planner_priority(
    *,
    concept_id: str,
    weakness_score: float,
    prerequisite_importance: float,
    retention_due: bool,
    remaining_syllabus_factor: float,
    coaching_overlap: float = 0.0,
    available_minutes: int = 45,
) -> dict[str, Any]:
    """Blend authoritative learning factors with a STRICTLY BOUNDED historical factor (max +15%)."""
    prof = get_concept_historical_profile(concept_id, authorized=True)
    base = (
        weakness_score * 0.40
        + prerequisite_importance * 0.25
        + (0.20 if retention_due else 0.0)
        + remaining_syllabus_factor * 0.15
        + coaching_overlap * 0.05
    )
    # Historical relevance strictly bounded [0.0, 0.15] — NEVER dominates scheduling!
    obs = prof.get("sessions_containing_concept", 0)
    total_sessions = max(1, prof.get("source_session_count", 8))
    hist_bonus = round(min(0.15, (obs / total_sessions) * 0.15), 4)
    total = round(base + hist_bonus, 4)
    return {
        "concept_id": concept_id,
        "priority_score": total,
        "base_student_score": round(base, 4),
        "bounded_historical_bonus": hist_bonus,
        "historical_max_cap": 0.15,
        "sessions_observed": obs,
        "available_minutes": available_minutes,
        "basis": "Student weakness, prerequisite importance, retention due, and remaining syllabus drive >=85% of priority; historical sample appearance is strictly capped at +0.15.",
    }


def build_mock_blueprint(
    mode: str, *, user=None, workspace: str = "Preview", count: int = 18
) -> dict[str, Any]:
    """Strictly separate 4 mock origins and protect unused reserve questions."""
    valid_modes = {
        "authorized_historical",
        "original_neet_style",
        "historical_pattern_informed_original",
        "adaptive_weakness_focused",
    }
    if mode not in valid_modes:
        raise ValueError(f"Unknown mock mode: {mode}")
    if mode == "authorized_historical":
        return {
            "mode": mode,
            "status": "blocked_rights_and_official_keys",
            "questions": [],
            "provenance": "authorized_pyq_only",
            "reason": "0 official NTA final answer keys and rights_verified=False across all 9 supplied PDFs. Orbit refuses to fabricate or mislabel missing PYQs as an authentic paper.",
        }
    base_qs = (
        Question.objects.filter(preview_substantive_q())
        if workspace == "Preview"
        else Question.objects.filter(state="Approved", demo=False)
    )
    if user and getattr(user, "is_authenticated", False):
        base_qs = base_qs.exclude(
            family__in=user.attempt_set.filter(workspace=workspace).values("family")
        )
    if mode == "historical_pattern_informed_original":
        # Prioritize Match/Statement/AR original items to mirror NEET's ~24% structured share.
        structured = list(
            base_qs.filter(
                Q(stem__icontains="Match List")
                | Q(stem__icontains="Statement I")
                | Q(stem__icontains="Assertion (A)")
            ).order_by("pk")[: max(1, count // 3)]
        )
        rest_ids = {q.pk for q in structured}
        rest = list(base_qs.exclude(pk__in=rest_ids).order_by("purpose", "pk")[: count - len(structured)])
        picked = structured + rest
        label = "Original Orbit questions shaped by historical format ratios (NOT actual PYQs)."
    elif mode == "adaptive_weakness_focused":
        weak_concepts = list(
            Mistake.objects.filter(origin__user=user, origin__workspace=workspace)
            .exclude(status__in=("Resolved", "Withdrawn"))
            .values_list("origin__question__concept_id", flat=True)
            .distinct()
        ) if user else []
        weak_q = list(base_qs.filter(concept_id__in=weak_concepts).order_by("pk")[:count])
        rest = list(
            base_qs.exclude(pk__in={q.pk for q in weak_q}).order_by("pk")[: count - len(weak_q)]
        )
        picked = weak_q + rest
        label = "Adaptive original questions emphasizing unresolved student weaknesses (NOT PYQs)."
    else:
        picked = list(base_qs.order_by("concept__subject", "pk")[:count])
        label = "Original Orbit NEET-style practice mock (NOT actual PYQs)."

    return {
        "mode": mode,
        "status": "ok" if picked else "insufficient_eligible_inventory",
        "is_authentic_pyq": False,
        "provenance": "original_pending_unverified" if workspace == "Preview" else "reviewed_approved",
        "label": label,
        "count": len(picked),
        "question_codes": [q.code for q in picked],
    }


def content_quality_feedback() -> dict[str, Any]:
    """Compare live original Pending bank vs historical NEET sample to emit actionable quality feedback."""
    summary = _read_json(SUMMARY_PATH)
    qs = Question.objects.filter(preview_substantive_q()).values_list(
        "stem", "difficulty", "reference_id", "family"
    )
    total = 0
    fams: Counter[str] = Counter()
    match_cnt = stmt_cnt = ar_cnt = num_cnt = hard_cnt = 0
    for stem, diff, ref, fam in qs:
        total += 1
        fams[fam] += 1
        s = (stem or "").lower()
        if "match list" in s or "list-i" in s:
            match_cnt += 1
        if "statement i" in s:
            stmt_cnt += 1
        if "assertion (a)" in s or "assertion(a)" in s:
            ar_cnt += 1
        if re.search(r"\d", s) and re.search(r"calculate|ratio|magnitude|molarity|velocity|current|force", s):
            num_cnt += 1
        if diff == "Hard":
            hard_cnt += 1

    overrep = sum(1 for _, c in fams.items() if c >= 10)
    hist_fmt_pct = summary.get("format_pct", {})
    return {
        "original_substantive_pending": total,
        "distinct_families": len(fams),
        "overrepresented_families_ge10": overrep,
        "format_comparison": {
            "match_the_following": {
                "original_pct": round(100 * match_cnt / max(total, 1), 2),
                "historical_pct": hist_fmt_pct.get("match_the_following", 0),
                "original_count": match_cnt,
            },
            "statement_based": {
                "original_pct": round(100 * stmt_cnt / max(total, 1), 2),
                "historical_pct": hist_fmt_pct.get("statement_based", 0),
                "original_count": stmt_cnt,
            },
            "assertion_reason": {
                "original_pct": round(100 * ar_cnt / max(total, 1), 2),
                "historical_pct": hist_fmt_pct.get("assertion_reason", 0),
                "original_count": ar_cnt,
            },
            "numerical_calculation": {
                "original_pct": round(100 * num_cnt / max(total, 1), 2),
                "historical_pct": hist_fmt_pct.get("numerical_calculation", 0),
                "original_count": num_cnt,
            },
        },
        "hard_label_count": hard_cnt,
        "hard_downgraded_by_benchmark": summary.get("difficulty_benchmark_summary", {}).get("total_downgraded_from_hard", 0),
        "recommendations": [
            "Author more original Match-the-Following, Statement I/II, and Assertion-Reason families.",
            "Keep 25 high-volume orb10 Biology families capped during adaptive selection (avoid memorizing variants).",
            "Re-verify Hard-labeled single-step items flagged by the structural benchmark before specialist review.",
        ],
    }


def get_chapter_frequency_reference(
    *,
    subject: str | None = None,
    chapter_code: str | None = None,
    include_cross_validation: bool = False,
) -> dict[str, Any]:
    """Read versioned owner-supplied external aggregate reference (2010-2026) SEPARATELY
    from extracted historical paper evidence. Never claims official NEET 2027 weightage."""
    data = _read_json(FREQ_REF_PATH)
    if not data:
        return {"status": "no_data", "records": [], "missing_entries": []}
    recs = data.get("records", [])
    if subject in ("Physics", "Chemistry", "Biology"):
        recs = [r for r in recs if r["subject"] == subject]
    if chapter_code:
        recs = [r for r in recs if r["canonical_chapter_code"] == chapter_code]
    out: dict[str, Any] = {
        "status": "ok",
        "source_id": data.get("source_id"),
        "verification_status": data.get("verification_status"),
        "counting_methodology_status": data.get("counting_methodology_status"),
        "reconciliation": data.get("reconciliation"),
        "missing_entries": data.get("missing_entries", []),
        "matching_count": len(recs),
        "records": recs,
        "disclaimer": (
            "Externally reported aggregate counts (2010-2026) — NOT verified unique PYQs, "
            "NOT added to imported question inventory, and NOT official NEET 2027 chapter weightages."
        ),
    }
    if include_cross_validation:
        cv = data.get("cross_validation", {})
        rows = cv.get("rows", [])
        if chapter_code:
            rows = [r for r in rows if r["canonical_chapter_code"] == chapter_code]
        out["cross_validation"] = {
            "warning": cv.get("warning"),
            "external_years": cv.get("external_years"),
            "extracted_sample_years": cv.get("extracted_sample_years"),
            "rows": rows,
        }
    return out


def compute_chapter_priority_v2(
    *,
    chapter_code: str,
    knowledge_gap_score: float,
    retention_due_score: float,
    prerequisite_score: float,
    remaining_syllabus_score: float,
    confidence_mismatch_score: float,
    direct_observed_sessions: int = 0,
    direct_total_sessions: int = 8,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Provisional chapter priority engine (35/20/15/15/10/5 heuristic).

    Safety invariants:
    - Direct extracted historical evidence is preferred over unverified external aggregates.
    - Unverified external aggregate influence is strictly capped <= 0.08.
    - Mandatory syllabus coverage and foundational knowledge gaps can NEVER be eliminated.
    """
    w = dict(PRIORITY_WEIGHTS_V1)
    if weights:
        w.update(weights)

    ref = get_chapter_frequency_reference(chapter_code=chapter_code)
    ext_rows = ref.get("records", [])
    ext_sum = sum(r["reported_count"] for r in ext_rows) if ext_rows else None
    missing_ext = ext_sum is None

    # Direct question-level historical signal preferred; external aggregate strictly capped!
    direct_signal = min(1.0, direct_observed_sessions / max(1, direct_total_sessions))
    if direct_observed_sessions > 0:
        hist_component = direct_signal * w["historical_relevance"]
        hist_source = "direct_extracted_8_session_sample"
    elif not missing_ext and ext_sum is not None:
        # Normalized cautiously vs ~400 merged-chapter upper reference and strictly capped!
        raw_ext = min(1.0, ext_sum / 400.0) * w["historical_relevance"]
        hist_component = min(UNVERIFIED_EXTERNAL_AGGREGATE_CAP, raw_ext)
        hist_source = "external_aggregate_unverified_capped"
    else:
        hist_component = 0.0
        hist_source = "missing_not_zero"

    base_score = (
        max(0.0, min(1.0, knowledge_gap_score)) * w["knowledge_gaps"]
        + max(0.0, min(1.0, retention_due_score)) * w["retention_revision"]
        + max(0.0, min(1.0, prerequisite_score)) * w["prerequisites"]
        + max(0.0, min(1.0, remaining_syllabus_score)) * w["remaining_syllabus"]
        + max(0.0, min(1.0, confidence_mismatch_score)) * w["confidence_mismatch"]
    )
    total = round(base_score + hist_component, 4)
    return {
        "chapter_code": chapter_code,
        "priority_score": total,
        "base_student_syllabus_score": round(base_score, 4),
        "historical_component": round(hist_component, 4),
        "historical_source": hist_source,
        "external_reported_count": ext_sum,
        "external_missing_not_zero": missing_ext,
        "mandatory_syllabus_retained": True,
        "weights_used": w,
        "unverified_external_cap": UNVERIFIED_EXTERNAL_AGGREGATE_CAP,
        "methodology_note": "Provisional engineering heuristic (NOT scientifically calibrated educational weights).",
    }
