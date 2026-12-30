"""Phase 53 — Safe Student Question Reporting & Audit Workflow.

Reuses existing append-only LearningEvent audit trail (ZERO schema migrations,
zero mutation of immutable Question rows, zero canonical answer-key edits,
compatible with least-privilege PostgreSQL orbit_runtime INSERT/SELECT grants).
"""

from __future__ import annotations

from hashlib import sha256
from typing import Any

from django.db import transaction
from django.utils import timezone

from .models import Attempt, LearningEvent, Question

REPORT_REASONS: dict[str, str] = {
    "incorrect_key": "Incorrect answer key",
    "ambiguous": "Ambiguous question wording",
    "multiple_correct": "Multiple options look correct",
    "incorrect_explanation": "Incorrect explanation",
    "missing_info": "Missing data or context",
    "broken_diagram": "Broken or unclear diagram",
    "incorrect_formula": "Incorrect formula or unit",
    "formatting": "Formatting or display problem",
    "out_of_syllabus": "Out-of-syllabus concern",
}


@transaction.atomic
def record_question_report(
    user,
    question: Question,
    *,
    reason: str,
    note: str = "",
    attempt=None,
) -> dict[str, Any]:
    """Record a student question issue via append-only LearningEvent.

    Never mutates Question rows or canonical answer keys automatically.
    Never widens PostgreSQL runtime permissions.
    """
    if reason not in REPORT_REASONS:
        raise ValueError(f"Unsupported report reason: {reason}")
    clean_note = (note or "").strip()[:400]
    now_ts = timezone.now()

    owned_attempt = None
    if attempt is not None and getattr(attempt, "user_id", None) == user.pk:
        owned_attempt = attempt
    else:
        owned_attempt = (
            Attempt.objects.filter(user=user, question=question)
            .order_by("-submitted", "-started")
            .first()
        )
        if owned_attempt is None:
            owned_attempt = (
                Attempt.objects.filter(user=user, family=question.family)
                .order_by("-submitted", "-started")
                .first()
            )

    if owned_attempt is None:
        return {
            "status": "no_attempt_context",
            "persisted": False,
            "question_code": question.code,
            "question_version": question.version,
            "reason": reason,
            "reason_label": REPORT_REASONS[reason],
            "canonical_key_modified": False,
            "requires_review": True,
            "detail": (
                "Reports are attached append-only to your own submitted attempt so "
                "immutable Question rows stay protected. Submit the question first to file a durable audit flag."
            ),
        }

    # Append-only unique event key (no UPDATE needed on study_learningevent or study_question)
    digest = sha256(
        f"{user.pk}:{question.pk}:{reason}:{clean_note}".encode("utf-8")
    ).hexdigest()[:12]
    event_key = f"question_reported:{digest}"[:80]
    ev, created = LearningEvent.objects.get_or_create(
        attempt=owned_attempt,
        event=event_key,
        defaults={
            "policy": "phase53-report-v1",
            "before": {
                "question_code": question.code,
                "question_version": question.version,
                "key": question.key,
                "state": question.state,
            },
            "after": {
                "reason": reason,
                "note": clean_note,
                "reported_at": now_ts.isoformat(),
                "status": "pending_review",
                "auto_regraded": False,
            },
        },
    )
    return {
        "status": "recorded" if created else "duplicate_already_recorded",
        "persisted": True,
        "event_id": ev.pk,
        "attempt_id": owned_attempt.pk,
        "question_code": question.code,
        "question_version": question.version,
        "reason": reason,
        "reason_label": REPORT_REASONS[reason],
        "canonical_key_modified": False,
        "requires_review": True,
    }
