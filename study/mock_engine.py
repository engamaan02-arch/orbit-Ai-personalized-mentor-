"""Phase 51F — Configurable Timed Full-Length NEET Mock Exam Engine (Core Service).

Strictly separate from adaptive diagnostics (study/diagnostics.py).
Zero schema migration required for core logic; ready to mount behind dedicated
0015_mock_engine persistence models once approved by the project owner.

Uses latest verified applicable NEET pattern (provisional for NEET 2027 until
official NTA/NMC 2027 notification is published):
- 180 compulsory questions: Physics 45, Chemistry 45, Biology 90 (Botany 45 + Zoology 45)
- Duration: 180 minutes (3 hours)
- Marking: +4 correct, -1 incorrect, 0 unattempted (max 720)
- Strict answer-leakage lock while mock is active
- Distinct question families only (never mixes duplicate family variants inside one mock)
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from django.utils import timezone

from study.models import Question

MOCK_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "neet_full_180_provisional": {
        "label": "Full-Length NEET Mock (180 Qs · 3 hr · Provisional 2027 Rules)",
        "duration_minutes": 180,
        "marking": {"correct": 4, "wrong": -1, "blank": 0},
        "subjects": {"Physics": 45, "Chemistry": 45, "Biology": 90},
        "provisional_rules": True,
        "official_source_note": "Based on latest applicable NEET pattern; verify official NTA 2027 bulletin when released.",
    },
    "subject_test_45": {
        "label": "Subject-Wise Timed Test (45 Qs · 45 min)",
        "duration_minutes": 45,
        "marking": {"correct": 4, "wrong": -1, "blank": 0},
        "subjects": {"Physics": 45},
        "provisional_rules": True,
        "official_source_note": "Focused subject simulation.",
    },
    "chapter_test_15": {
        "label": "Chapter-Wise Timed Test (15 Qs · 18 min)",
        "duration_minutes": 18,
        "marking": {"correct": 4, "wrong": -1, "blank": 0},
        "total_questions": 15,
        "provisional_rules": True,
        "official_source_note": "Short chapter mastery check.",
    },
    "weak_concepts_20": {
        "label": "Weak-Concepts Mixed Test (20 Qs · 25 min)",
        "duration_minutes": 25,
        "marking": {"correct": 4, "wrong": -1, "blank": 0},
        "total_questions": 20,
        "provisional_rules": True,
        "official_source_note": "Targets unassessed or previously missed concepts using unseen families.",
    },
}


@dataclass
class MockExamState:
    exam_id: str
    blueprint_key: str
    workspace: str
    question_ids: list[int]
    started_at: datetime
    duration_minutes: int
    marking: dict[str, int]
    responses: dict[int, int | None] = field(default_factory=dict)
    marked_for_review: set[int] = field(default_factory=set)
    confidences: dict[int, str] = field(default_factory=dict)
    submitted_at: datetime | None = None
    provisional_rules: bool = True

    @property
    def is_active(self) -> bool:
        return self.submitted_at is None

    @property
    def deadline(self) -> datetime:
        return self.started_at + timedelta(minutes=self.duration_minutes)

    def seconds_remaining(self, *, at: datetime | None = None) -> int:
        if not self.is_active:
            return 0
        now_ts = at or timezone.now()
        return max(0, int((self.deadline - now_ts).total_seconds()))

    def is_expired(self, *, at: datetime | None = None) -> bool:
        return self.is_active and self.seconds_remaining(at=at) == 0


def assemble_mock_questions(
    blueprint_key: str,
    workspace: str,
    *,
    subject_filter: str | None = None,
    concept_ids: list[str] | None = None,
    excluded_families: set[str] | None = None,
) -> dict[str, Any]:
    """Select unseen, family-distinct original independent questions matching a mock blueprint."""
    bp = MOCK_BLUEPRINTS.get(blueprint_key)
    if not bp:
        raise ValueError(f"Unknown mock blueprint: {blueprint_key}")

    state_filter = "Pending" if workspace == "Preview" else ("Demo" if workspace == "Demo" else "Approved")
    base_qs = (
        Question.objects.select_related("concept")
        .filter(state=state_filter, demo=(workspace == "Demo"))
        .exclude(code__startswith="p5e-gap-")
        .exclude(purpose="Guided")
    )
    if excluded_families:
        base_qs = base_qs.exclude(family__in=excluded_families)
    if concept_ids:
        base_qs = base_qs.filter(concept_id__in=concept_ids)

    seen_families: set[str] = set()
    picked: list[Question] = []
    shortfalls: dict[str, int] = {}

    if "subjects" in bp:
        subject_targets = (
            {subject_filter: bp["subjects"].get(subject_filter, 45)}
            if subject_filter
            else bp["subjects"]
        )
        for subj, target in subject_targets.items():
            got = 0
            for q in base_qs.filter(concept__subject=subj).order_by("concept_id", "family", "id"):
                if q.family in seen_families:
                    continue
                seen_families.add(q.family)
                picked.append(q)
                got += 1
                if got >= target:
                    break
            if got < target:
                shortfalls[subj] = target - got
    else:
        target = int(bp["total_questions"])
        qs = base_qs.filter(concept__subject=subject_filter) if subject_filter else base_qs
        for q in qs.order_by("concept_id", "family", "id"):
            if q.family in seen_families:
                continue
            seen_families.add(q.family)
            picked.append(q)
            if len(picked) >= target:
                break
        if len(picked) < target:
            shortfalls["total"] = target - len(picked)

    return {
        "blueprint_key": blueprint_key,
        "blueprint": bp,
        "questions": picked,
        "selected_count": len(picked),
        "unique_families": len(seen_families),
        "shortfalls": shortfalls,
        "is_full_supply": len(shortfalls) == 0,
        "separate_from_diagnostics": True,
    }


def record_answer(
    state: MockExamState,
    question_id: int,
    option_index: int | None,
    *,
    confidence: str = "",
    mark_review: bool | None = None,
    at: datetime | None = None,
) -> dict[str, Any]:
    """Save answer with strict timer protection and ZERO answer leakage while active."""
    if not state.is_active:
        return {"accepted": False, "reason": "mock_already_submitted"}
    if state.is_expired(at=at):
        return {"accepted": False, "reason": "timer_expired_submit_required"}
    if question_id not in state.question_ids:
        return {"accepted": False, "reason": "question_not_in_mock"}
    if option_index is not None and option_index not in (0, 1, 2, 3):
        return {"accepted": False, "reason": "invalid_option"}
    state.responses[question_id] = option_index
    if confidence:
        state.confidences[question_id] = confidence
    if mark_review is True:
        state.marked_for_review.add(question_id)
    elif mark_review is False:
        state.marked_for_review.discard(question_id)
    return {
        "accepted": True,
        "seconds_remaining": state.seconds_remaining(at=at),
        "solution_revealed": False,  # Strict anti-leakage guarantee!
    }


def palette_summary(state: MockExamState) -> list[dict[str, Any]]:
    """Build NTA-style navigation palette statuses (answered / review / unanswered)."""
    out = []
    for idx, qid in enumerate(state.question_ids, 1):
        answered = state.responses.get(qid) is not None
        reviewed = qid in state.marked_for_review
        if answered and reviewed:
            status = "answered_and_marked"
        elif reviewed:
            status = "marked_for_review"
        elif answered:
            status = "answered"
        else:
            status = "unanswered"
        out.append({"number": idx, "question_id": qid, "status": status})
    return out


def submit_and_analyze_mock(
    state: MockExamState,
    questions: list[Question],
    *,
    at: datetime | None = None,
) -> dict[str, Any]:
    """Finalize mock atomically in memory, compute +4/-1/0 breakdown & corrective roadmap."""
    if not state.is_active:
        raise ValueError("Mock exam has already been submitted.")
    state.submitted_at = at or timezone.now()

    q_map = {q.pk: q for q in questions}
    mc = int(state.marking["correct"])
    mw = int(state.marking["wrong"])
    mb = int(state.marking["blank"])

    total_score = 0
    correct_n = wrong_n = blank_n = 0
    by_subject: dict[str, dict[str, int]] = defaultdict(
        lambda: {"score": 0, "correct": 0, "wrong": 0, "blank": 0}
    )
    by_difficulty: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "wrong": 0, "blank": 0})
    concept_errors: Counter[str] = Counter()
    high_conf_wrong: list[str] = []
    review_items: list[dict[str, Any]] = []

    for qid in state.question_ids:
        q = q_map[qid]
        subj = q.concept.subject
        diff = q.difficulty or "Unknown"
        ans = state.responses.get(qid)
        conf = state.confidences.get(qid, "")

        if ans is None:
            blank_n += 1
            total_score += mb
            by_subject[subj]["blank"] += 1
            by_subject[subj]["score"] += mb
            by_difficulty[diff]["blank"] += 1
            outcome = "unanswered"
        elif ans == q.key:
            correct_n += 1
            total_score += mc
            by_subject[subj]["correct"] += 1
            by_subject[subj]["score"] += mc
            by_difficulty[diff]["correct"] += 1
            outcome = "correct"
        else:
            wrong_n += 1
            total_score += mw
            by_subject[subj]["wrong"] += 1
            by_subject[subj]["score"] += mw
            by_difficulty[diff]["wrong"] += 1
            concept_errors[q.concept_id] += 1
            if conf in ("Fully confident", "Sure"):
                high_conf_wrong.append(q.concept_id)
            outcome = "wrong"

        review_items.append(
            {
                "question_id": qid,
                "code": q.code,
                "concept_id": q.concept_id,
                "subject": subj,
                "difficulty": diff,
                "selected": ans,
                "correct_key": q.key,
                "outcome": outcome,
                "explanation": q.explanation,
                "confidence": conf,
            }
        )

    attempted = correct_n + wrong_n
    corrective_roadmap = [
        {
            "concept_id": cid,
            "errors": cnt,
            "high_confidence_miss": cid in high_conf_wrong,
            "recommended_next": "targeted_teaching_then_fresh_independent_retest",
        }
        for cid, cnt in concept_errors.most_common(12)
    ]

    return {
        "exam_id": state.exam_id,
        "blueprint_key": state.blueprint_key,
        "workspace": state.workspace,
        "separate_from_diagnostics": True,
        "provisional_rules": state.provisional_rules,
        "total_score": total_score,
        "max_score": len(state.question_ids) * mc,
        "correct": correct_n,
        "wrong": wrong_n,
        "blank": blank_n,
        "accuracy_pct": round(100.0 * correct_n / attempted, 1) if attempted else 0.0,
        "by_subject": dict(by_subject),
        "by_difficulty": dict(by_difficulty),
        "high_confidence_wrong_concepts": list(dict.fromkeys(high_conf_wrong)),
        "corrective_roadmap": corrective_roadmap,
        "review_items": review_items,
        "disclaimer": (
            "Mock score reflects this specific sample under provisional rules — not a guaranteed NEET 2027 score or rank."
        ),
    }
