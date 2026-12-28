"""Question connection graph and response-driven next-question-type predictor.

Strictly reuses Orbit's authoritative Attempt, Mistake, Question, Concept, and
Dependency records. Never fabricates PYQ history, chapter weightages, exam
probabilities, or academic approvals.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from django.conf import settings

from study import diagnostics
from study.models import Attempt, Dependency, Mistake, Question

QUESTION_TYPES: tuple[str, ...] = (
    "assertion_reason",
    "statement_based",
    "match_following",
    "graph_diagram",
    "numerical",
    "process_sequence",
    "misconception_trap",
    "conceptual",
)

_ASSERTION_RE = re.compile(
    r"\bassertion\b.*\breason\b|\bassertion\s*\(a\)", re.I | re.S
)
_STATEMENT_RE = re.compile(
    r"\bstatement\s*(?:i|ii|1|2)\b|\bconsider the following statements\b|\bhow many of the above\b",
    re.I,
)
_MATCH_RE = re.compile(
    r"\bmatch\s+(?:list|column|the following)\b|\blist[- ]i\b.*\blist[- ]ii\b|\bcolumn[- ]i\b.*\bcolumn[- ]ii\b",
    re.I | re.S,
)
_DIAGRAM_RE = re.compile(
    r"\b(graph|diagram|figure|plot|curve|circuit shown|ray diagram|shown below|shown in the)\b",
    re.I,
)
_SEQUENCE_RE = re.compile(
    r"\b(correct (?:order|sequence)|arrange\b|chronological|increasing order|decreasing order|step[- ]wise)\b",
    re.I,
)
_TRAP_RE = re.compile(
    r"\b(incorrect|not true|false statement|except|mismatch|wrong pair|does not)\b",
    re.I,
)
_NUMERICAL_RE = re.compile(
    r"\b(calculate|compute|find the value|magnitude of|ratio of|how many moles|volume of|mass of|current in|voltage|resistance|velocity|acceleration|energy of|wavelength|half[- ]life|ph of|molarity|molality)\b|\d+(?:\.\d+)?\s*(?:m/s|m/s\^2|cm|mm|nm|kg|g|mol|molar|l|ml|k|°c|j|kj|ev|v|a|ω|ohm|hz|pa|atm|n|w|s|min|hr)\b",
    re.I,
)

_LOW_CONFIDENCE = frozenset({"Unsure", "Guess", "I don't know"})
_HIGH_CONFIDENCE = frozenset({"Fully confident"})

_SKILL_TO_TYPE: dict[str, str] = {
    "calculation": "numerical",
    "numerical": "numerical",
    "matching": "match_following",
    "ordered pair": "process_sequence",
    "mismatch identification": "misconception_trap",
    "direct recall": "conceptual",
    "conceptual": "conceptual",
    "assertion-reason": "assertion_reason",
    "assertion_reason": "assertion_reason",
    "statement": "statement_based",
    "statement_based": "statement_based",
    "diagram": "graph_diagram",
    "graph": "graph_diagram",
}


def classify_question_type(
    stem: str,
    *,
    skill: str = "",
    diagram: str = "",
    metadata: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Deterministically classify a question into one canonical NEET question type."""
    meta = metadata or {}
    explicit = (
        str(meta.get("format") or meta.get("question_type") or "").strip().lower()
    )
    if explicit in QUESTION_TYPES:
        return {"question_type": explicit, "confidence": "high", "basis": "metadata"}
    if explicit in _SKILL_TO_TYPE:
        return {
            "question_type": _SKILL_TO_TYPE[explicit],
            "confidence": "high",
            "basis": "metadata_format",
        }

    norm_skill = (skill or "").strip().lower()
    if norm_skill in _SKILL_TO_TYPE:
        return {
            "question_type": _SKILL_TO_TYPE[norm_skill],
            "confidence": "high",
            "basis": "skill",
        }

    text = (stem or "").strip()
    if diagram or _DIAGRAM_RE.search(text):
        return {
            "question_type": "graph_diagram",
            "confidence": "high" if diagram else "medium",
            "basis": "diagram_field" if diagram else "stem_cue",
        }
    if _ASSERTION_RE.search(text):
        return {
            "question_type": "assertion_reason",
            "confidence": "high",
            "basis": "stem_cue",
        }
    if _MATCH_RE.search(text):
        return {
            "question_type": "match_following",
            "confidence": "high",
            "basis": "stem_cue",
        }
    if _STATEMENT_RE.search(text):
        return {
            "question_type": "statement_based",
            "confidence": "high",
            "basis": "stem_cue",
        }
    if _SEQUENCE_RE.search(text):
        return {
            "question_type": "process_sequence",
            "confidence": "medium",
            "basis": "stem_cue",
        }
    if _NUMERICAL_RE.search(text):
        return {
            "question_type": "numerical",
            "confidence": "medium",
            "basis": "stem_cue",
        }
    if _TRAP_RE.search(text):
        return {
            "question_type": "misconception_trap",
            "confidence": "medium",
            "basis": "stem_cue",
        }
    if text:
        return {
            "question_type": "conceptual",
            "confidence": "low",
            "basis": "default_fallback",
        }
    return {"question_type": "conceptual", "confidence": "low", "basis": "empty_stem"}


def _load_staged_pack(filename: str) -> list[dict[str, Any]]:
    path = Path(settings.BASE_DIR) / ".audit/content-staging/json-packs" / filename
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("records", [])) if isinstance(data, dict) else []
    except (OSError, ValueError):
        return []


def _dedupe_warning_for_misconceptions(records: list[dict[str, Any]]) -> list[str]:
    seen: set[str] = set()
    dups: list[str] = []
    for r in records:
        rid = str(r.get("id", ""))
        if rid and rid in seen and rid not in dups:
            dups.append(rid)
        seen.add(rid)
    return dups


def build_question_connection(
    question: Question | dict[str, Any],
    *,
    include_staff_pending: bool = False,
    formulas: list[dict[str, Any]] | None = None,
    misconceptions: list[dict[str, Any]] | None = None,
    prerequisites: list[dict[str, Any]] | None = None,
    pyq_slots: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a structured connection node linking a question to concepts, formulas,
    misconceptions, prerequisites, question type, and honest PYQ status.

    Pending staged formula/misconception packs are NEVER exposed unless
    ``include_staff_pending=True`` (to preserve student Reviewed boundaries).
    """
    if isinstance(question, Question):
        q_code = question.code
        q_family = question.family
        concept_id = question.concept_id
        secondary_ids = list(question.secondary.values_list("code", flat=True))
        stem = question.stem
        skill = question.skill
        diagram = question.diagram
        difficulty = question.difficulty
        review_state = question.state
        q_prereq_ids = list(question.prerequisites.values_list("code", flat=True))
        meta: dict[str, Any] = {}
    else:
        q_code = str(question.get("code") or question.get("id") or "")
        q_family = str(question.get("family") or q_code)
        concept_id = question.get("concept_id") or question.get("concept")
        secondary_ids = list(question.get("secondary_concept_ids") or [])
        stem = str(question.get("stem") or "")
        skill = str(question.get("skill") or "")
        diagram = str(question.get("diagram") or "")
        difficulty = str(question.get("difficulty") or "Unknown")
        review_state = str(
            question.get("state") or question.get("review_state") or "Pending"
        )
        q_prereq_ids = list(question.get("prerequisite_concept_ids") or [])
        meta = dict(question)

    qtype = classify_question_type(stem, skill=skill, diagram=diagram, metadata=meta)

    linked_formulas: list[dict[str, Any]] = []
    if formulas is not None:
        linked_formulas = [f for f in formulas if f.get("concept_id") == concept_id]
    elif include_staff_pending and concept_id:
        for r in _load_staged_pack("formulas-phase5e3-rich.json") or _load_staged_pack(
            "formulas-phase5e3.json"
        ):
            if r.get("concept_id") == concept_id:
                linked_formulas.append(
                    {
                        "id": r.get("id"),
                        "name": r.get("name"),
                        "expression": r.get("expression"),
                        "review_state": r.get("review_state", "pending_review"),
                    }
                )

    linked_misconceptions: list[dict[str, Any]] = []
    data_warnings: list[str] = []
    if misconceptions is not None:
        linked_misconceptions = [
            m for m in misconceptions if m.get("concept_id") == concept_id
        ]
    elif include_staff_pending and concept_id:
        raw_m = _load_staged_pack(
            "misconceptions-phase5e3-rich.json"
        ) or _load_staged_pack("misconceptions-phase5e3.json")
        dup_ids = _dedupe_warning_for_misconceptions(raw_m)
        if dup_ids:
            data_warnings.append(f"duplicate_misconception_ids:{','.join(dup_ids)}")
        for r in raw_m:
            if r.get("concept_id") == concept_id:
                linked_misconceptions.append(
                    {
                        "id": r.get("id"),
                        "statement": r.get("statement"),
                        "correction": r.get("correction"),
                        "review_state": r.get("review_state", "pending_review"),
                    }
                )

    linked_prereqs: list[dict[str, Any]] = []
    if prerequisites is not None:
        linked_prereqs = list(prerequisites)
    elif concept_id:
        edges = Dependency.objects.filter(target_id=concept_id).values(
            "source_id", "kind", "review"
        )
        linked_prereqs = [
            {
                "prerequisite_concept_id": e["source_id"],
                "kind": e["kind"],
                "review_status": e["review"],
            }
            for e in edges
        ]

    # Only include verified rights-cleared PYQ links; never fabricate matches or weightages.
    verified_pyqs = [
        p
        for p in (pyq_slots or [])
        if p.get("rights_verified") is True and p.get("concept_id") == concept_id
    ]
    pyq_slot = (
        {
            "status": "linked_verified_pyq",
            "matched_pyqs": verified_pyqs,
            "chapter_weightage": None,
            "source_policy": "rights_verified_only",
        }
        if verified_pyqs
        else {
            "status": "no_authorized_pyq",
            "matched_pyqs": [],
            "chapter_weightage": None,
            "source_policy": "NTA prior permission required before ingesting full PYQs/keys.",
        }
    )

    return {
        "question_code": q_code,
        "family": q_family,
        "concept_id": concept_id,
        "secondary_concept_ids": secondary_ids,
        "question_specific_prerequisites": q_prereq_ids,
        "question_type": qtype["question_type"],
        "classification_confidence": qtype["confidence"],
        "classification_basis": qtype["basis"],
        "difficulty": difficulty,
        "skill": skill,
        "review_state": review_state,
        "formulas": linked_formulas[:6],
        "misconceptions": linked_misconceptions[:6],
        "prerequisites": linked_prereqs[:10],
        "pyq_slot": pyq_slot,
        "data_warnings": data_warnings,
    }


def _next_escalated_type(current_type: str) -> str:
    escalation = {
        "conceptual": "assertion_reason",
        "numerical": "statement_based",
        "misconception_trap": "match_following",
        "statement_based": "assertion_reason",
        "assertion_reason": "match_following",
        "match_following": "process_sequence",
        "process_sequence": "assertion_reason",
        "graph_diagram": "numerical",
    }
    return escalation.get(current_type, "assertion_reason")


def recommend_next_question_type(
    user,
    workspace: str,
    *,
    concept_id: str | None = None,
) -> dict[str, Any]:
    """Predict the most useful next practice question type strictly from the owner's
    measured Attempt/Mistake evidence inside ``workspace``.

    Explicitly never invents NEET chapter weightages, PYQ frequencies, or exam
    appearance probabilities.
    """
    qs = (
        Attempt.objects.filter(user=user, workspace=workspace)
        .exclude(submitted=None)
        .select_related("question__concept")
        .order_by("-submitted", "-pk")
    )
    if concept_id:
        qs = qs.filter(question__concept_id=concept_id)
    attempts = list(qs[:60])

    # Aggregate outcomes by question_type and concept
    by_type: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "wrong": 0, "hc_wrong": 0, "lc_correct": 0}
    )
    by_concept: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total": 0, "correct": 0, "wrong": 0, "hc_wrong": 0, "lc_correct": 0}
    )
    seen_families: set[str] = set()
    latest_hc_wrong: tuple[str, str] | None = None
    latest_lc_correct: tuple[str, str] | None = None

    for a in attempts:
        q = a.question
        seen_families.add(q.family)
        qtype = classify_question_type(q.stem, skill=q.skill, diagram=q.diagram)[
            "question_type"
        ]
        cid = q.concept_id or "unmapped"
        for bucket in (by_type[qtype], by_concept[cid]):
            bucket["total"] += 1
            if a.correct is True:
                bucket["correct"] += 1
                if a.confidence in _LOW_CONFIDENCE:
                    bucket["lc_correct"] += 1
            elif a.correct is False:
                bucket["wrong"] += 1
                if a.confidence in _HIGH_CONFIDENCE:
                    bucket["hc_wrong"] += 1
        if (
            latest_hc_wrong is None
            and a.correct is False
            and a.confidence in _HIGH_CONFIDENCE
        ):
            latest_hc_wrong = (cid, qtype)
        if (
            latest_lc_correct is None
            and a.correct is True
            and a.confidence in _LOW_CONFIDENCE
        ):
            latest_lc_correct = (cid, qtype)

    open_mistakes = (
        Mistake.objects.filter(origin__user=user, origin__workspace=workspace)
        .exclude(status="Verified")
        .count()
    )
    policy_ready = bool(diagnostics.policy()["ready"])

    base = {
        "status": "ok",
        "workspace": workspace,
        "evidence_attempts": len(attempts),
        "open_mistakes_count": open_mistakes,
        "avoid_families_count": len(seen_families),
        "pyq_signal": None,
        "chapter_weightage": None,
        "predicted_exam_probability": None,
        "honesty_note": (
            "Recommendation is strictly driven by your measured Orbit responses; "
            "zero authorized PYQs are ingested so no chapter weightage or exam probability is claimed."
        ),
        "by_question_type": dict(by_type),
    }

    if workspace == "Reviewed" and not policy_ready:
        return {
            **base,
            "status": "blocked_pending_review",
            "recommended_question_type": None,
            "purpose": None,
            "target_concept": concept_id,
            "uncertainty": "high",
            "reason": "Reviewed academic pool awaits independent specialist approval (0 approved questions).",
        }

    if len(attempts) < 3:
        return {
            **base,
            "status": "insufficient_evidence",
            "recommended_question_type": "conceptual",
            "purpose": "Diagnostic",
            "target_concept": concept_id,
            "uncertainty": "high",
            "reason": (
                f"Only {len(attempts)} submitted attempt(s) found; gather at least 3 baseline "
                "responses before adapting question format."
            ),
        }

    # Priority 1: High-confidence incorrect -> misconception trap / numerical check
    if latest_hc_wrong is not None:
        cid, failed_type = latest_hc_wrong
        rec_type = "numerical" if failed_type == "numerical" else "misconception_trap"
        return {
            **base,
            "recommended_question_type": rec_type,
            "purpose": "Corrective",
            "target_concept": None if cid == "unmapped" else cid,
            "uncertainty": "medium",
            "reason": (
                f"High-confidence incorrect answer detected on '{cid}' ({failed_type}); "
                f"target underlying misconception with a fresh {rec_type} family."
            ),
        }

    # Priority 2: Low-confidence correct -> independent verification in harder format
    if latest_lc_correct is not None:
        cid, passed_type = latest_lc_correct
        rec_type = (
            "assertion_reason"
            if passed_type != "assertion_reason"
            else "statement_based"
        )
        return {
            **base,
            "recommended_question_type": rec_type,
            "purpose": "Retest",
            "target_concept": None if cid == "unmapped" else cid,
            "uncertainty": "medium",
            "reason": (
                f"Correct answer on '{cid}' had low confidence (unsure/guess); "
                f"verify independent understanding with a fresh {rec_type} family."
            ),
        }

    # Priority 3: Weakest question type with at least 2 attempts (< 60% accuracy)
    weak_types = [
        (stats["correct"] / stats["total"], -stats["wrong"], qt)
        for qt, stats in by_type.items()
        if stats["total"] >= 2 and (stats["correct"] / stats["total"]) < 0.60
    ]
    if weak_types:
        weak_types.sort()
        acc, _, qt = weak_types[0]
        weak_cid = min(
            by_concept.items(),
            key=lambda kv: (kv[1]["correct"] / max(1, kv[1]["total"]), -kv[1]["wrong"]),
        )[0]
        return {
            **base,
            "recommended_question_type": qt,
            "purpose": "Guided",
            "target_concept": None if weak_cid == "unmapped" else weak_cid,
            "uncertainty": "medium",
            "reason": (
                f"Accuracy on '{qt}' is {round(acc * 100)}% across recent attempts; "
                "prioritize guided corrective practice in this format."
            ),
        }

    # Priority 4: Strong recent accuracy -> escalate format on a fresh unseen family
    dominant_type = max(by_type.items(), key=lambda kv: kv[1]["total"])[0]
    next_type = _next_escalated_type(dominant_type)
    target_cid = concept_id or max(by_concept.items(), key=lambda kv: kv[1]["total"])[0]
    return {
        **base,
        "recommended_question_type": next_type,
        "purpose": "Retest",
        "target_concept": None if target_cid == "unmapped" else target_cid,
        "uncertainty": "low",
        "reason": (
            f"Recent accuracy on '{dominant_type}' is solid; step up transfer rigor "
            f"with a fresh '{next_type}' family (avoiding {len(seen_families)} seen family/families)."
        ),
    }


def build_graph_summary(
    user,
    workspace: str,
    *,
    concept_id: str | None = None,
    limit: int = 12,
) -> dict[str, Any]:
    """Return bounded, permission-safe question-connection nodes for inspection."""
    limit = max(1, min(30, limit))
    qs = Question.objects.select_related("concept").prefetch_related(
        "secondary", "prerequisites"
    )
    if workspace == "Demo":
        qs = qs.filter(demo=True)
    elif user.is_staff:
        qs = qs.filter(demo=False)
    else:
        qs = qs.filter(demo=False, state="Approved")
    if concept_id:
        qs = qs.filter(concept_id=concept_id)
    nodes = [
        build_question_connection(q, include_staff_pending=bool(user.is_staff))
        for q in qs.order_by("code")[:limit]
    ]
    type_counts: dict[str, int] = defaultdict(int)
    for n in nodes:
        type_counts[n["question_type"]] += 1
    return {
        "workspace": workspace,
        "staff_pending_included": bool(user.is_staff),
        "returned_nodes": len(nodes),
        "type_counts": dict(type_counts),
        "authorized_pyqs_linked": sum(
            len(n["pyq_slot"]["matched_pyqs"]) for n in nodes
        ),
        "nodes": nodes,
    }
