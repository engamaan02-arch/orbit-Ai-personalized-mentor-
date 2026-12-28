"""Unified read-only student learning profile, personalized decisions & plan proposals.

Strictly reuses existing authoritative engines (mastery, revision, planner, diagnostics,
coaching) and NEVER fabricates student weaknesses, scores, or academic approvals.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from django.db import transaction
from django.utils import timezone

from study import diagnostics, mastery, planner, revision
from study.models import (
    Attempt,
    CoachingActivity,
    DailyAvailability,
    Mistake,
    StudyPlan,
)


def state_fingerprint(user, workspace: str) -> str:
    """Stable hash of authoritative student state for stale-proposal detection."""
    att_cnt = Attempt.objects.filter(user=user, workspace=workspace).count()
    last_att = (
        Attempt.objects.filter(user=user, workspace=workspace)
        .order_by("-pk")
        .values_list("pk", "submitted", "correct")
        .first()
    )
    mistake_cnt = Mistake.objects.filter(
        origin__user=user, origin__workspace=workspace
    ).count()
    plan_last = (
        StudyPlan.objects.filter(user=user, workspace=workspace)
        .order_by("-pk")
        .values_list("pk", "updated")
        .first()
        if hasattr(StudyPlan, "updated")
        else StudyPlan.objects.filter(user=user, workspace=workspace)
        .order_by("-pk")
        .values_list("pk")
        .first()
    )
    coach_cnt = CoachingActivity.objects.filter(
        enrollment__user=user, enrollment__workspace=workspace, cancelled=False
    ).count()
    prof = getattr(user, "profile", None)
    daily = getattr(prof, "daily_minutes", None) if prof else None
    raw = json.dumps(
        {
            "u": user.pk,
            "w": workspace,
            "att": att_cnt,
            "last_att": str(last_att),
            "mk": mistake_cnt,
            "plan": str(plan_last),
            "coach": coach_cnt,
            "daily": daily,
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def build_learning_profile(user, workspace: str) -> dict[str, Any]:
    """Build an owner-scoped, PII-minimized read-only learning profile."""
    attempts = list(
        Attempt.objects.filter(user=user, workspace=workspace)
        .select_related("question__concept")
        .order_by("-pk")[:50]
    )
    submitted = [a for a in attempts if a.submitted is not None]
    wrong = [a for a in submitted if a.correct is False]
    low_conf_right = [
        a
        for a in submitted
        if a.correct is True and a.confidence in ("Unsure", "Guess", "I don't know")
    ]
    high_conf_wrong = [
        a for a in submitted if a.correct is False and a.confidence == "Fully confident"
    ]
    mistakes = list(
        Mistake.objects.filter(origin__user=user, origin__workspace=workspace)
        .select_related("origin__question__concept")
        .order_by("-pk")[:15]
    )
    open_mistakes = [m for m in mistakes if m.status != "Verified"]
    m_profile = mastery.profile(user, workspace) if hasattr(mastery, "profile") else {}
    rev_queue = []
    try:
        rev_data = revision.queue(user, workspace)
        rev_queue = list(rev_data) if isinstance(rev_data, (list, tuple)) else []
    except Exception:
        rev_queue = []

    coaching_pending = (
        CoachingActivity.objects.filter(
            enrollment__user=user, enrollment__workspace=workspace, cancelled=False
        )
        .exclude(progress="Completed")
        .count()
    )
    prof = getattr(user, "profile", None)
    daily_minutes = getattr(prof, "daily_minutes", None) if prof else None
    policy_ready = bool(diagnostics.policy()["ready"])

    return {
        "workspace": workspace,
        "reviewed_gate_ready": policy_ready,
        "evidence_sufficient": len(submitted) >= 3,
        "recent_attempts_count": len(submitted),
        "recent_wrong_count": len(wrong),
        "low_confidence_correct_count": len(low_conf_right),
        "high_confidence_wrong_count": len(high_conf_wrong),
        "open_mistakes_count": len(open_mistakes),
        "recent_weak_concepts": list(
            dict.fromkeys(
                a.question.concept_id
                for a in wrong
                if getattr(a.question, "concept_id", None)
            )
        )[:5],
        "high_conf_wrong_concepts": list(
            dict.fromkeys(
                a.question.concept_id
                for a in high_conf_wrong
                if getattr(a.question, "concept_id", None)
            )
        )[:5],
        "low_conf_right_concepts": list(
            dict.fromkeys(
                a.question.concept_id
                for a in low_conf_right
                if getattr(a.question, "concept_id", None)
            )
        )[:5],
        "revision_due_count": len(rev_queue),
        "coaching_items_count": coaching_pending,
        "daily_minutes": daily_minutes,
        "mastery_summary_available": bool(m_profile),
        "state_fingerprint": state_fingerprint(user, workspace),
    }


def decide_learning_path(
    profile: dict[str, Any],
    intent: str,
    *,
    concept_id: str | None = None,
    time_minutes: int | None = None,
) -> dict[str, Any]:
    """Select an honest evidence-based recommendation across the 9 canonical paths (A–I)."""
    cap = time_minutes or profile.get("daily_minutes") or 60
    workspace = profile["workspace"]

    # Path H: Missing approved academic content in Reviewed workspace
    if workspace == "Reviewed" and not profile["reviewed_gate_ready"]:
        return {
            "path_code": "H_missing_approved_content",
            "recommended_action": "Independent academic review is still pending for Reviewed content. Use the Demo workspace or complete staff review for the P0 slice (ohm, mole, cell).",
            "concept_id": concept_id,
            "reason": "Reviewed academic gate is closed (zero approved questions/docs).",
            "supporting_evidence": ["policy_ready=False"],
            "estimated_minutes": None,
            "uncertainty": "high",
            "missing_information": ["Approved Reviewed academic inventory"],
            "confirmation_required": False,
        }

    # Path D: Confident incorrect answer -> misconception correction
    if profile["high_conf_wrong_concepts"] and intent in (
        "explain_mistake",
        "identify_misconception",
        "explain_mastery",
        "study_priorities_today",
    ):
        target = concept_id or profile["high_conf_wrong_concepts"][0]
        return {
            "path_code": "D_confident_incorrect",
            "recommended_action": f"Review the underlying misconception on '{target}' before attempting another timed problem.",
            "concept_id": target,
            "reason": "Recent attempt was answered incorrectly with high confidence.",
            "supporting_evidence": [
                f"high_confidence_wrong_count={profile['high_confidence_wrong_count']}"
            ],
            "estimated_minutes": min(cap, 25),
            "uncertainty": "medium",
            "missing_information": [],
            "confirmation_required": False,
        }

    # Path C: Correct answer with low confidence -> gather independent evidence
    if profile["low_conf_right_concepts"] and intent in (
        "explain_mastery",
        "study_priorities_today",
        "analyze_progress",
    ):
        target = concept_id or profile["low_conf_right_concepts"][0]
        return {
            "path_code": "C_low_confidence_correct",
            "recommended_action": f"Attempt a fresh independent practice family on '{target}' to verify understanding beyond guessing.",
            "concept_id": target,
            "reason": "Recent correct answer had low confidence (unsure/guess).",
            "supporting_evidence": [
                f"low_confidence_correct_count={profile['low_confidence_correct_count']}"
            ],
            "estimated_minutes": min(cap, 20),
            "uncertainty": "medium",
            "missing_information": [],
            "confirmation_required": False,
        }

    # Path F: Demonstrated concept with overdue revision
    if profile["revision_due_count"] > 0 and intent in (
        "recommend_revision",
        "study_priorities_today",
        "plan_study_time",
    ):
        return {
            "path_code": "F_overdue_revision",
            "recommended_action": "Clear due delayed-retention checks from the revision queue first.",
            "concept_id": concept_id,
            "reason": f"{profile['revision_due_count']} item(s) currently appear in the revision queue.",
            "supporting_evidence": [
                f"revision_due_count={profile['revision_due_count']}"
            ],
            "estimated_minutes": min(cap, 30),
            "uncertainty": "low",
            "missing_information": [],
            "confirmation_required": False,
        }

    # Path B: Confirmed recent weakness -> prerequisite + corrective learning
    if profile["recent_weak_concepts"] and intent in (
        "identify_weak_chapters",
        "explain_mistake",
        "study_priorities_today",
        "analyze_progress",
    ):
        target = concept_id or profile["recent_weak_concepts"][0]
        return {
            "path_code": "B_confirmed_weakness",
            "recommended_action": f"Review prerequisites and complete corrective practice for '{target}'.",
            "concept_id": target,
            "reason": "Recent submitted mistakes cluster around this concept.",
            "supporting_evidence": [
                f"recent_wrong_count={profile['recent_wrong_count']}"
            ],
            "estimated_minutes": min(cap, 35),
            "uncertainty": "medium",
            "missing_information": [],
            "confirmation_required": False,
        }

    # Path I: Coaching backlog overload
    if intent == "explain_coaching_backlog" or (
        profile["coaching_items_count"] > 0 and intent == "plan_study_time"
    ):
        return {
            "path_code": "I_coaching_backlog",
            "recommended_action": f"Fit highest-priority coaching items inside your available {cap}-minute capacity without skipping rest/revision.",
            "concept_id": concept_id,
            "reason": f"{profile['coaching_items_count']} coaching record(s) found; capacity respected.",
            "supporting_evidence": [
                f"coaching_items_count={profile['coaching_items_count']}",
                f"capacity_minutes={cap}",
            ],
            "estimated_minutes": cap,
            "uncertainty": "medium",
            "missing_information": [],
            "confirmation_required": True,
        }

    # Path A: Insufficient evidence -> initial diagnostic assessment
    if not profile["evidence_sufficient"]:
        return {
            "path_code": "A_unknown_concept_diagnostic",
            "recommended_action": "Complete an initial diagnostic check before prioritizing chapters; insufficient submitted evidence exists to rank weaknesses reliably.",
            "concept_id": concept_id,
            "reason": f"Only {profile['recent_attempts_count']} recent submitted attempt(s) available.",
            "supporting_evidence": [
                f"recent_attempts_count={profile['recent_attempts_count']}"
            ],
            "estimated_minutes": min(cap, 20),
            "uncertainty": "high",
            "missing_information": [
                "At least 3 submitted diagnostic/practice attempts"
            ],
            "confirmation_required": False,
        }

    # Default balanced guidance
    return {
        "path_code": "E_independent_retest",
        "recommended_action": "Continue with one focused concept revision and one fresh independent retest family.",
        "concept_id": concept_id,
        "reason": "Current evidence is active with no acute high-confidence error cluster.",
        "supporting_evidence": [
            f"recent_attempts_count={profile['recent_attempts_count']}"
        ],
        "estimated_minutes": min(cap, 30),
        "uncertainty": "low",
        "missing_information": [],
        "confirmation_required": False,
    }


def build_plan_proposal(
    user,
    workspace: str,
    profile: dict[str, Any],
    *,
    time_minutes: int | None = None,
    reason: str = "",
) -> dict[str, Any]:
    """Generate a read-only, state-fingerprinted study plan proposal requiring confirmation."""
    cap = time_minutes or profile.get("daily_minutes") or 60
    fp = profile["state_fingerprint"]
    slots: list[dict[str, Any]] = []
    remaining = cap
    if profile["open_mistakes_count"] > 0 and remaining >= 20:
        slots.append({"block": "Corrective mistake review", "minutes": 20})
        remaining -= 20
    if profile["revision_due_count"] > 0 and remaining >= 20:
        slots.append({"block": "Overdue revision queue", "minutes": 20})
        remaining -= 20
    if remaining > 0:
        slots.append(
            {"block": "Focused concept learning / diagnostic", "minutes": remaining}
        )
    token = hashlib.sha256(
        f"{user.pk}:{workspace}:{fp}:{cap}:{reason}".encode("utf-8")
    ).hexdigest()[:20]
    return {
        "proposal_id": token,
        "workspace": workspace,
        "state_fingerprint": fp,
        "capacity_minutes": cap,
        "reason": reason or "Adjusted to current evidence and stated capacity.",
        "blocks": slots,
        "confirmation_required": True,
        "status": "proposed",
        "created_at": timezone.now().isoformat(),
    }


@transaction.atomic
def confirm_plan_proposal(
    user,
    workspace: str,
    proposal: dict[str, Any],
    *,
    accepted_ids: set[str] | None = None,
    apply_changes: bool = True,
) -> dict[str, Any]:
    """Idempotently confirm & atomically apply a proposal if live state is not stale.

    Updates canonical DailyAvailability for today + creates a new StudyPlan generation
    using the existing planner service. Never mutates completed PlannedWork, attempts,
    grades, mastery, or academic approvals.
    """
    if not isinstance(proposal, dict) or proposal.get("workspace") != workspace:
        return {
            "status": "invalid",
            "message": "Proposal workspace mismatch or malformed payload.",
        }
    pid = str(proposal.get("proposal_id", ""))
    if not pid:
        return {"status": "invalid", "message": "Missing proposal_id."}
    if accepted_ids is not None and pid in accepted_ids:
        return {
            "status": "already_confirmed",
            "proposal_id": pid,
            "message": "Proposal was already applied (idempotent).",
            "mutated_mastery": False,
        }
    current_fp = state_fingerprint(user, workspace)
    if proposal.get("state_fingerprint") != current_fp:
        return {
            "status": "stale",
            "proposal_id": pid,
            "message": "Your learning state changed since this proposal was generated. Request a fresh proposal first.",
            "mutated_mastery": False,
        }

    cap = proposal.get("capacity_minutes")
    if type(cap) is not int or not 15 <= cap <= 720:
        return {
            "status": "invalid",
            "proposal_id": pid,
            "message": "Proposed daily capacity must be between 15 and 720 minutes.",
            "mutated_mastery": False,
        }

    avail_id = None
    plan_id = None
    generation = None
    if apply_changes:
        today = timezone.localdate()
        avail, _ = DailyAvailability.objects.update_or_create(
            user=user,
            date=today,
            defaults={"minutes": cap},
        )
        avail_id = avail.pk

        # Build canonical planner snapshot using authoritative study.planner.build()
        try:
            snap = planner.build(user, workspace)
        except Exception:
            snap = {
                "source": "ai_brain_proposal",
                "proposal_id": pid,
                "capacity_minutes": cap,
                "blocks": proposal.get("blocks", []),
            }
        if not isinstance(snap, dict):
            snap = {"blocks": proposal.get("blocks", []), "capacity_minutes": cap}
        snap = dict(snap)
        snap["applied_proposal_id"] = pid
        snap["proposed_blocks"] = proposal.get("blocks", [])

        last_gen = (
            StudyPlan.objects.filter(user=user, workspace=workspace, day=today)
            .order_by("-generation")
            .values_list("generation", flat=True)
            .first()
            or 0
        )
        generation = last_gen + 1
        plan = StudyPlan.objects.create(
            user=user,
            workspace=workspace,
            day=today,
            generation=generation,
            policy="brain-proposal-v1",
            reason=f"Applied proposal {pid[:12]} ({cap} min)"[:200],
            snapshot=snap,
        )
        plan_id = plan.pk

    if accepted_ids is not None:
        accepted_ids.add(pid)
    return {
        "status": "applied" if apply_changes else "confirmed",
        "proposal_id": pid,
        "availability_id": avail_id,
        "plan_id": plan_id,
        "generation": generation,
        "capacity_minutes": cap,
        "blocks": proposal.get("blocks", []),
        "preserved_completed_work": True,
        "mutated_mastery": False,
        "message": (
            f"Applied {cap}-minute availability & saved StudyPlan generation #{generation} "
            "(completed tasks and mastery untouched)."
            if apply_changes
            else "Proposal verified against live state."
        ),
    }
