"""Phase 53 — Central Autonomous Adaptive NEET Decision Orchestrator.

Unifies Orbit's existing canonical engines (Attempt, Mistake, MockExamSession,
Knowledge Graph, Mastery, Retention, Planner, Capacity, Coaching, Historical
Intelligence, and Offline AI) into ONE deterministic, versioned, idempotent,
evidence-referenced decision brain — WITHOUT duplicating parallel databases
or requiring paid external LLM APIs (INR 0).

Never claims guaranteed NEET scores, never mistakes guided/easy volume for
advanced mastery, and never modifies Areeba's or another student's records.
"""

from __future__ import annotations

from datetime import timedelta
from hashlib import sha256
from typing import Any

from django.utils import timezone

from . import engine, journey_v2
from .models import (
    Attempt,
    CoachingActivity,
    Mistake,
    MockExamSession,
    PlannedWork,
    Profile,
    StudyPlan,
)

ORCHESTRATOR_POLICY_VERSION = "phase53-orchestrator-v1"
MASTERY_STATES = (
    "Unassessed",
    "Foundational learning required",
    "Developing",
    "Basic understanding demonstrated",
    "Application demonstrated",
    "Strong evidence",
    "Retained",
    "Weakness reopened",
)
HIGH_DIFF_LABELS = frozenset({"Hard", "Challenging", "Multi-concept"})
MED_PLUS_LABELS = frozenset({"Medium", "Hard", "Challenging", "Multi-concept"})


def _human_dur(minutes: int) -> str:
    h, m = divmod(max(0, int(minutes)), 60)
    if h and m:
        return f"{h}h {m}m"
    return f"{h}h" if h else f"{m}m"


def classify_difficulty_aware_mastery(
    attempts: list[Attempt],
    *,
    has_open_mistake: bool = False,
    had_prior_strong: bool = False,
    retention_failed: bool = False,
    retention_passed: bool = False,
) -> dict[str, Any]:
    """Difficulty-aware 8-state mastery classifier (strictly prevents easy-volume inflation!).

    Solving 100 Easy questions NEVER produces 'Strong evidence' or 'Retained' without
    independent Medium/Hard family transfer AND delayed retention.
    """
    indep = [
        a
        for a in attempts
        if a.submitted is not None
        and not a.invalid
        and a.independent
        and a.answer is not None
        and a.confidence not in ("Guess", "I don't know")
    ]
    if not indep:
        return {
            "state": "Unassessed",
            "reason": "No independent non-guess attempts recorded yet.",
            "independent_families": 0,
            "easy_correct": 0,
            "medium_plus_correct": 0,
            "hard_correct": 0,
            "uncertainty": "high",
        }

    if retention_failed or (had_prior_strong and has_open_mistake):
        return {
            "state": "Weakness reopened",
            "reason": "A previously strong concept failed a delayed check or reopened via a new miss.",
            "independent_families": len({a.family for a in indep}),
            "easy_correct": sum(1 for a in indep if a.correct and a.question.difficulty == "Easy"),
            "medium_plus_correct": sum(1 for a in indep if a.correct and a.question.difficulty in MED_PLUS_LABELS),
            "hard_correct": sum(1 for a in indep if a.correct and a.question.difficulty in HIGH_DIFF_LABELS),
            "uncertainty": "moderate",
        }

    fams = {a.family for a in indep}
    easy_ok = len({a.family for a in indep if a.correct and (a.question.difficulty or "Medium") == "Easy"})
    med_plus_ok = len({a.family for a in indep if a.correct and (a.question.difficulty or "Medium") in MED_PLUS_LABELS})
    hard_ok = len({a.family for a in indep if a.correct and (a.question.difficulty or "Medium") in HIGH_DIFF_LABELS})
    acc = sum(1 for a in indep if a.correct) / len(indep)

    if has_open_mistake or acc < 0.45:
        state = "Foundational learning required"
        reason = "Open mistake or low independent accuracy — rebuild concept foundation first."
        unc = "moderate"
    elif med_plus_ok >= 3 and hard_ok >= 1 and retention_passed and acc >= 0.80:
        state = "Retained"
        reason = "Independent Medium/Hard transfer plus delayed retention verified across distinct families."
        unc = "low"
    elif med_plus_ok >= 3 and hard_ok >= 1 and acc >= 0.80:
        state = "Strong evidence"
        reason = "Strong independent performance including Hard application; delayed retention check still required."
        unc = "low_to_moderate"
    elif med_plus_ok >= 2 and acc >= 0.65:
        state = "Application demonstrated"
        reason = "Consistent Medium+ independent accuracy across distinct families."
        unc = "moderate"
    elif len(fams) >= 2 and acc >= 0.60:
        state = "Basic understanding demonstrated"
        reason = (
            "Easy-only independent checks passed — Medium/Hard application still required for strong mastery."
            if med_plus_ok == 0 and easy_ok > 0
            else "Initial independent understanding observed; continue mixed-difficulty checks."
        )
        unc = "moderate"
    else:
        state = "Developing"
        reason = "Early independent evidence observed; more unseen families needed."
        unc = "high"

    return {
        "state": state,
        "reason": reason,
        "independent_families": len(fams),
        "easy_correct": easy_ok,
        "medium_plus_correct": med_plus_ok,
        "hard_correct": hard_ok,
        "accuracy_pct": round(100.0 * acc, 1),
        "uncertainty": unc,
    }


def evaluate_backlog_recovery(
    user, workspace: str, *, at=None, recovery_days: int = 7
) -> dict[str, Any]:
    """Detect missed days / incomplete work & compute sustainable 7-day redistribution (never punitive)."""
    now_ts = at or timezone.now()
    today = timezone.localdate(now_ts)
    last_att = (
        Attempt.objects.filter(user=user, workspace=workspace, submitted__isnull=False)
        .order_by("-submitted")
        .values_list("submitted", flat=True)
        .first()
    )
    last_plan = (
        StudyPlan.objects.filter(user=user, workspace=workspace)
        .order_by("-day", "-generation")
        .first()
    )
    missed_days = 0
    if last_att:
        missed_days = max(0, (today - timezone.localdate(last_att)).days - 1)
    elif last_plan:
        missed_days = max(0, (today - last_plan.day).days)

    deferred_count = PlannedWork.objects.filter(
        user=user, workspace=workspace, status="Deferred"
    ).count()
    open_mistakes = Mistake.objects.filter(
        origin__user=user,
        origin__workspace=workspace,
        status__in=("Correction assigned", "Linked miss", "Reopened"),
    ).count()

    # Estimate backlog minutes conservatively without dumping everything on day 1!
    est_backlog_min = deferred_count * 12 + open_mistakes * 10
    daily_addon = (
        round(est_backlog_min / max(1, recovery_days))
        if est_backlog_min > 0
        else 0
    )
    needs_recovery = missed_days >= 2 or deferred_count >= 3
    streak_days = 0
    if last_att:
        att_dates = set(
            Attempt.objects.filter(
                user=user,
                workspace=workspace,
                submitted__date__gte=today - timedelta(days=30),
            ).values_list("submitted__date", flat=True)
        )
        d = today if today in att_dates else (today - timedelta(days=1))
        while d in att_dates:
            streak_days += 1
            d -= timedelta(days=1)

    return {
        "missed_days": missed_days,
        "deferred_tasks": deferred_count,
        "open_mistakes": open_mistakes,
        "estimated_backlog_minutes": est_backlog_min,
        "recovery_days": recovery_days,
        "daily_recovery_minutes": daily_addon,
        "needs_recovery": needs_recovery,
        "streak_days": streak_days,
        "message": (
            f"Welcome back — {missed_days} missed day(s) detected. Orbit spreads recovery "
            f"(~{_human_dur(daily_addon)}/day over {recovery_days} days) alongside new syllabus work, "
            "keeping essential prerequisites and never piling everything onto today."
            if needs_recovery
            else "On track — no backlog redistribution needed."
        ),
    }


def evaluate_assessment_cadence(
    user, workspace: str, *, at=None, cumulative_interval_days: int = 3
) -> dict[str, Any]:
    """Recommend cumulative tests (~every 2–3 study days) & horizon-aware full mocks."""
    now_ts = at or timezone.now()
    today = timezone.localdate(now_ts)
    last_mock = (
        MockExamSession.objects.filter(
            user=user, workspace=workspace, state__in=("Submitted", "Expired")
        )
        .order_by("-submitted_at")
        .first()
    )
    days_since_mock = (
        (today - timezone.localdate(last_mock.submitted_at)).days
        if (last_mock and last_mock.submitted_at)
        else None
    )
    cap = journey_v2.compute_authoritative_capacity(user)
    days_left = cap.get("days_remaining")
    full_mock_every = 7 if (days_left is not None and days_left <= 60) else 14
    full_mock_due = (
        last_mock is not None and days_since_mock is not None and days_since_mock >= full_mock_every
    )
    recent_checks = Attempt.objects.filter(
        user=user,
        workspace=workspace,
        submitted__date__gte=today - timedelta(days=cumulative_interval_days),
        independent=True,
    ).count()
    cumulative_due = recent_checks >= 5 and (
        days_since_mock is None or days_since_mock >= cumulative_interval_days
    )
    return {
        "cumulative_interval_days": cumulative_interval_days,
        "days_since_last_mock": days_since_mock,
        "full_mock_every_days": full_mock_every,
        "cumulative_due": cumulative_due,
        "full_mock_due": full_mock_due,
        "next_assessment_kind": (
            "full_mock"
            if full_mock_due
            else ("cumulative_test" if cumulative_due else "concept_checks")
        ),
        "reason": (
            f"Full-length mock recommended ({days_since_mock} days since last timed mock)."
            if full_mock_due
            else (
                f"Cumulative mixed check recommended (~every {cumulative_interval_days} study days)."
                if cumulative_due
                else "Continue focused concept checks and spaced retention."
            )
        ),
    }


def evaluate_target_feasibility(user, workspace: str) -> dict[str, Any]:
    """Honest gap between latest observed full mock & target (NEVER guarantees marks for hours!)."""
    prof = Profile.objects.filter(user=user).first()
    target = int(prof.target) if (prof and prof.target) else None
    latest_full = (
        MockExamSession.objects.filter(
            user=user,
            workspace=workspace,
            mode_kind__in=("full", "baseline_180"),
            state__in=("Submitted", "Expired"),
        )
        .order_by("-submitted_at")
        .first()
    )
    latest_score = (
        int(latest_full.result_snapshot.get("total_score", 0))
        if (latest_full and latest_full.result_snapshot)
        else None
    )
    cap = journey_v2.compute_authoritative_capacity(user)
    usable_h = float(cap.get("usable_hours") or 0.0)
    gap = (target - latest_score) if (target is not None and latest_score is not None) else None
    return {
        "target_score": target,
        "latest_full_mock_score": latest_score,
        "score_gap": gap,
        "usable_hours_remaining": usable_h,
        "days_remaining": cap.get("days_remaining"),
        "sustainable_note": (
            "Orbit caps daily plans with rest buffers and sleep-friendly breaks. "
            "No mathematical formula guarantees that studying X hours yields a specific NEET score."
        ),
        "insufficient_evidence": latest_score is None,
    }


def recommend_external_lecture(user, concept_id: str, workspace: str) -> dict[str, Any] | None:
    """Suggest an external coaching lecture (e.g. PW) on repeated gaps — check always required afterward!"""
    miss_n = Mistake.objects.filter(
        origin__user=user,
        origin__workspace=workspace,
        origin__question__concept_id=concept_id,
        status__in=("Correction assigned", "Linked miss", "Reopened"),
    ).count()
    if miss_n < 2:
        return None
    pending_lec = CoachingActivity.objects.filter(
        enrollment__user=user, enrollment__workspace=workspace, cancelled=False
    ).exclude(progress="Completed").exists()
    return {
        "concept_id": concept_id,
        "repeat_misses": miss_n,
        "platform_hint": (
            getattr(getattr(user, "profile", None), "coaching", "") or "your coaching platform (e.g. PW)"
        ),
        "pending_coaching_activity": pending_lec,
        "action": (
            "Watch the focused concept lecture on your coaching platform, mark it complete in Orbit Coaching, "
            "then pass an independent concept check (watching alone does not establish mastery)."
        ),
        "url": "/coaching/",
    }


def decide_next_activity(user, workspace: str, *, at=None) -> dict[str, Any]:
    """Single canonical deterministic decision packet driving the entire Orbit dashboard."""
    now_ts = at or timezone.now()
    reason_codes: list[str] = []
    evidence_refs: list[str] = []

    active_att = (
        Attempt.objects.filter(user=user, workspace=workspace, submitted=None, parked=False)
        .select_related("question__concept")
        .first()
    )
    active_mock = (
        MockExamSession.objects.filter(user=user, workspace=workspace, state="Running")
        .order_by("-started_at")
        .first()
    )
    has_baseline_180 = MockExamSession.objects.filter(
        user=user,
        workspace=workspace,
        mode_kind="baseline_180",
        state__in=("Submitted", "Expired"),
    ).exists()

    backlog = evaluate_backlog_recovery(user, workspace, at=now_ts)
    cadence = evaluate_assessment_cadence(user, workspace, at=now_ts)
    feasibility = evaluate_target_feasibility(user, workspace)

    # Check if student has an explicit mistake queue first
    rows = engine.queue(user, workspace)
    retest_row = next((r for r in rows if r["mode"] == "Retest" and r["question"]), None)
    ret_row = next((r for r in rows if r["mode"] == "Retention" and r["question"]), None)
    prac_row = next((r for r in rows if r["question"]), None)

    # Bounded aggregate historical tie-breaker (zero double-counting, works with 0 playable PYQs!)
    hist_note = ""
    try:
        from intelligence.historical_learning import bounded_aggregate_weight

        if prac_row:
            bw = bounded_aggregate_weight(prac_row["concept"].code)
            if bw["weight"] > 0:
                hist_note = f" (historical sample observed={bw['observed_appearance_count']}, cap<=0.15)"
    except Exception:
        pass

    if active_mock:
        primary = {
            "kind": "resume_mock",
            "title": f"Resume {active_mock.title}",
            "subject": "Mixed",
            "concept_id": "",
            "duration_minutes": max(1, int((active_mock.expires_at - now_ts).total_seconds() // 60)),
            "reason": "An active timed mock is running — finish before starting new tasks.",
            "expected_evidence": "Submitted mock snapshot, subject breakdown & mistake analysis.",
            "url": f"/mocks/{active_mock.public_id}/",
        }
        reason_codes.append("active_mock_in_progress")
        evidence_refs.append(f"mock:{active_mock.public_id}")
    elif active_att:
        primary = {
            "kind": "resume_assessment",
            "title": f"Resume {active_att.question.concept.name}",
            "subject": active_att.question.concept.subject,
            "concept_id": active_att.question.concept_id,
            "duration_minutes": 3,
            "reason": "Finish your in-progress check before moving on.",
            "expected_evidence": "Submitted independent response.",
            "url": f"/quiz/{active_att.pk}/",
        }
        reason_codes.append("active_attempt_in_progress")
        evidence_refs.append(f"attempt:{active_att.pk}")
    elif retest_row:
        lec = recommend_external_lecture(user, retest_row["concept"].code, workspace)
        primary = {
            "kind": "corrective_retest",
            "title": f"Fix & retest {retest_row['concept'].name}",
            "subject": retest_row["concept"].subject,
            "concept_id": retest_row["concept"].code,
            "duration_minutes": int(retest_row.get("minutes") or 5),
            "reason": f"Open mistake detected — complete fresh independent retest.{hist_note}",
            "expected_evidence": "Correct answer on an unseen question family.",
            "url": "/review/",
            "lecture_suggestion": lec,
        }
        reason_codes.append("open_mistake_retest")
        if lec:
            reason_codes.append("repeat_gap_lecture_suggested")
    elif ret_row:
        primary = {
            "kind": "delayed_retention",
            "title": f"Quick recall: {ret_row['concept'].name}",
            "subject": ret_row["concept"].subject,
            "concept_id": ret_row["concept"].code,
            "duration_minutes": int(ret_row.get("minutes") or 3),
            "reason": "Spaced revision due to verify long-term retention.",
            "expected_evidence": "Fresh delayed recall pass.",
            "url": "/learning/",
        }
        reason_codes.append("delayed_retention_due")
    elif cadence["full_mock_due"]:
        primary = {
            "kind": "full_mock",
            "title": "Take a Full-Length 180-Q NEET Mock",
            "subject": "Mixed",
            "concept_id": "",
            "duration_minutes": 180,
            "reason": cadence["reason"],
            "expected_evidence": "Subject-wise scores, negative-marking audit & updated roadmap priorities.",
            "url": "/mocks/",
        }
        reason_codes.append("cadence_full_mock_due")
    elif cadence["cumulative_due"]:
        primary = {
            "kind": "cumulative_assessment",
            "title": "Take a 20-Q Cumulative Weak-Concept Test",
            "subject": "Mixed",
            "concept_id": "",
            "duration_minutes": 25,
            "reason": cadence["reason"],
            "expected_evidence": "Mixed-context transfer across recent chapters.",
            "url": "/mocks/",
        }
        reason_codes.append("cadence_cumulative_due")
    elif prac_row:
        primary = {
            "kind": "focused_practice",
            "title": f"Practice {prac_row['concept'].name}",
            "subject": prac_row["concept"].subject,
            "concept_id": prac_row["concept"].code,
            "duration_minutes": int(prac_row.get("minutes") or 5),
            "reason": f"{prac_row['reason']}{hist_note}",
            "expected_evidence": "Independent attempt updating mastery state.",
            "url": "/practice/",
        }
        reason_codes.append("next_syllabus_practice")
    else:
        primary = {
            "kind": "concept_lesson",
            "title": "Open Learn Map or Ask AI Tutor",
            "subject": "Mixed",
            "concept_id": "",
            "duration_minutes": 20,
            "reason": "No eligible pending question matched in this workspace.",
            "expected_evidence": "Concept review before next eligible check.",
            "url": "/map/",
        }
        reason_codes.append("insufficient_inventory_fallback")

    primary["human_duration"] = _human_dur(primary["duration_minutes"])
    fp_raw = f"{ORCHESTRATOR_POLICY_VERSION}:{user.pk}:{workspace}:{primary['kind']}:{primary['concept_id']}:{backlog['missed_days']}:{cadence['next_assessment_kind']}"
    decision_id = sha256(fp_raw.encode()).hexdigest()[:16]

    return {
        "policy_version": ORCHESTRATOR_POLICY_VERSION,
        "decision_id": decision_id,
        "engine_kind": "deterministic_offline",
        "external_ai_used": False,
        "external_ai_cost_inr": 0,
        "workspace": workspace,
        "has_baseline_180": has_baseline_180,
        "primary_action": primary,
        "reason_codes": reason_codes,
        "evidence_refs": evidence_refs,
        "backlog_recovery": backlog,
        "assessment_cadence": cadence,
        "target_feasibility": feasibility,
        "decided_at": now_ts.isoformat(),
    }


BRANCH_ORDER = (
    "Physics",
    "Physical Chemistry",
    "Organic Chemistry",
    "Inorganic Chemistry",
    "Botany",
    "Zoology",
)


def branch_label_for_concept(subject: str, concept_code: str = "", chapter: str = "") -> str:
    """Classify every concept into the 6 canonical student-facing NEET branches."""
    code = (concept_code or "").lower()
    chap = (chapter or "").lower()
    if subject == "Physics":
        return "Physics"
    if subject == "Chemistry":
        if code.startswith(("c1-", "c2-", "c3-", "c4-", "c5-", "c6-", "c7-", "c8-")):
            return "Physical Chemistry"
        if code.startswith(("c9-", "c10-", "c11-", "c12-", "c20-")):
            return "Inorganic Chemistry"
        if code.startswith(("c13-", "c14-", "c15-", "c16-", "c17-", "c18-", "c19-")):
            return "Organic Chemistry"
        if any(k in chap for k in ("organic", "hydrocarbon", "haloalkane", "alcohol", "phenol", "ether", "aldehyde", "ketone", "amine", "biomolecule", "polymer", "aromatic")):
            return "Organic Chemistry"
        if any(k in chap for k in ("periodic", "block", "coordination", "metallurgy", "hydrogen", "salt", "bonding", "inorganic")):
            return "Inorganic Chemistry"
        return "Physical Chemistry"
    if subject == "Biology":
        if code.startswith(("b1-", "b2-", "b3-", "b4-", "b6-1", "b6-2")):
            return "Botany"
        if code.startswith(("b5-", "b6-3", "b6-4", "b6-5", "b6-6", "b8-")):
            return "Zoology"
        if any(k in chap for k in ("animal", "human", "digestion", "breathing", "circulation", "excret", "locomotion", "neural", "endocrine", "reproduct", "health", "disease", "evolution", "zoology", "biotech")):
            return "Zoology"
        return "Botany"
    return subject or "Other"


def build_subject_tree(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Organize flat concept queue rows into Branch -> Chapter -> Concept hierarchy."""
    branches: dict[str, dict[str, Any]] = {}
    for row in rows:
        c = row["concept"]
        b_label = branch_label_for_concept(c.subject, c.code, c.chapter)
        b = branches.setdefault(
            b_label,
            {
                "label": b_label,
                "subject": c.subject,
                "chapters": {},
                "concept_count": 0,
                "assessed_count": 0,
                "right": 0,
                "count": 0,
                "due_count": 0,
            },
        )
        ch_name = (c.chapter or "General").strip()
        ch = b["chapters"].setdefault(
            ch_name,
            {
                "name": ch_name,
                "concepts": [],
                "assessed_count": 0,
                "right": 0,
                "count": 0,
                "due_count": 0,
            },
        )
        ch["concepts"].append(row)
        b["concept_count"] += 1
        cnt = int(row.get("count") or 0)
        rgt = int(row.get("right") or 0)
        if cnt:
            b["assessed_count"] += 1
            ch["assessed_count"] += 1
            b["right"] += rgt
            b["count"] += cnt
            ch["right"] += rgt
            ch["count"] += cnt
        if row.get("mode") == "Retention" or row.get("status") == "Needs practice":
            b["due_count"] += 1
            ch["due_count"] += 1

    ordered_keys = [k for k in BRANCH_ORDER if k in branches] + [
        k for k in sorted(branches) if k not in BRANCH_ORDER
    ]
    result: list[dict[str, Any]] = []
    for k in ordered_keys:
        b = branches[k]
        chap_list = []
        for ch_name in sorted(b["chapters"]):
            ch = b["chapters"][ch_name]
            ch["concept_count"] = len(ch["concepts"])
            ch["accuracy_pct"] = round(100 * ch["right"] / ch["count"]) if ch["count"] else None
            chap_list.append(ch)
        b["chapter_count"] = len(chap_list)
        b["chapters"] = chap_list
        b["accuracy_pct"] = round(100 * b["right"] / b["count"]) if b["count"] else None
        result.append(b)
    return result


def subject_branch_analytics(user, workspace: str) -> dict[str, Any]:
    """Separate honest analytics for Overall, PCB, Chem sub-branches & Bio sub-branches."""
    atts = list(
        Attempt.objects.filter(
            user=user, workspace=workspace, submitted__isnull=False, invalid=False, independent=True
        ).select_related("question__concept")
    )
    by_bucket: dict[str, dict[str, int]] = {}

    def _bump(label: str, correct: bool | None):
        b = by_bucket.setdefault(label, {"correct": 0, "wrong": 0, "blank": 0})
        if correct is True:
            b["correct"] += 1
        elif correct is False:
            b["wrong"] += 1
        else:
            b["blank"] += 1

    for a in atts:
        c = a.question.concept
        subj = c.subject
        _bump(subj, a.correct)
        bl = branch_label_for_concept(subj, c.code, c.chapter)
        if bl != subj:
            _bump(bl, a.correct)

    rows = []
    for label in (
        "Physics",
        "Chemistry",
        "Biology",
        "Physical Chemistry",
        "Organic Chemistry",
        "Inorganic Chemistry",
        "Botany",
        "Zoology",
    ):
        if label not in by_bucket:
            rows.append({"label": label, "correct": 0, "wrong": 0, "blank": 0, "total": 0, "accuracy_pct": None})
            continue
        b = by_bucket[label]
        tot = b["correct"] + b["wrong"]
        rows.append(
            {
                "label": label,
                **b,
                "total": tot,
                "accuracy_pct": round(100.0 * b["correct"] / tot, 1) if tot else None,
            }
        )

    # Strictly separate real full/timed mock trends (never mixes practice items!)
    mock_trend = []
    for s in (
        MockExamSession.objects.filter(
            user=user, workspace=workspace, state__in=("Submitted", "Expired")
        )
        .order_by("submitted_at")[:20]
    ):
        snap = s.result_snapshot or {}
        if snap:
            mock_trend.append(
                {
                    "public_id": str(s.public_id),
                    "title": s.title,
                    "mode_kind": s.mode_kind,
                    "date": s.submitted_at.date().isoformat() if s.submitted_at else "",
                    "score": int(snap.get("total_score", 0)),
                    "max_score": int(snap.get("max_score", 720)),
                    "pct": round(100.0 * int(snap.get("total_score", 0)) / max(1, int(snap.get("max_score", 720))), 1),
                    "negative_marks": int(snap.get("negative_marks", 0)),
                }
            )
    return {"branches": rows, "mock_trend": mock_trend, "total_independent_attempts": len(atts)}
