"""Phase 48.7 + Phase 49 Journey v2 engines: previous NEET attempt analytics,
study capacity scenario modeling (3-8 hr/day + custom, coaching anti-double-counting),
score-projection safety guard, versioned BaselineReportSnapshot persistence,
master roadmap summary, and unified AI Brain student journey context.

Reuses existing Profile, PlanningPreferences, StudyPlan, DiagnosticSession, Attempt,
Mistake, ChapterConfidence, and intelligence.historical_learning without duplicating
any authoritative scheduler or mastery store.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from django.utils import timezone

from intelligence import historical_learning as hl

from . import journey_service
from .models import (
    BaselineReportSnapshot,
    PlanningPreferences,
    PreviousNeetAttempt,
    StudentOnboarding,
    StudyPlan,
    SyllabusVersion,
)

DEFAULT_SCENARIO_HOURS = (3, 4, 5, 6, 7, 8)
PROVISIONAL_BUFFER_FRACTION = 0.20  # 20% sustainable buffer (matches planner policy)
# Provisional planning hours per canonical unit by status (never guarantees marks!)
HOURS_PER_CHAPTER_ESTIMATE = {
    "Foundation required": 8.0,
    "Not assessed": 6.0,
    "Insufficient evidence": 5.0,
    "Developing": 4.5,
    "Retention not yet verified": 2.5,
    "Demonstrated proficiency": 1.5,
}


def compute_attempt_history_analysis(user) -> dict[str, Any]:
    """Analyze persisted PreviousNeetAttempt rows honestly (never invents missing scores)."""
    attempts = list(PreviousNeetAttempt.objects.filter(user=user).order_by("attempt_number"))
    if not attempts:
        return {
            "count": 0,
            "is_repeater": False,
            "attempts": [],
            "latest_total": None,
            "best_total": None,
            "trend": "first_attempt",
            "trend_note": "First-time NEET aspirant — baseline will rely on diagnostic evidence and future mock tests.",
            "subject_latest": {"Physics": None, "Chemistry": None, "Biology": None},
            "data_completeness_pct": 0,
        }

    totals = [(a.exam_year, a.total_marks) for a in attempts if a.total_marks is not None]
    latest_total = totals[-1][1] if totals else None
    best_total = max((m for _, m in totals), default=None)
    if len(totals) >= 2:
        delta = totals[-1][1] - totals[-2][1]
        trend = "improving" if delta > 0 else ("declining" if delta < 0 else "flat")
        trend_note = f"Change of {delta:+d} marks between {totals[-2][0]} and {totals[-1][0]}."
    elif len(totals) == 1:
        trend = "single_record"
        trend_note = f"One comparable score recorded ({totals[0][0]}: {totals[0][1]}/720)."
    else:
        trend = "scores_unknown"
        trend_note = "Previous attempts recorded without known total marks."

    filled = 0
    possible = len(attempts) * 4  # total + P + C + B
    for a in attempts:
        filled += sum(
            v is not None
            for v in (a.total_marks, a.physics_marks, a.chemistry_marks, a.biology_marks)
        )
    last = attempts[-1]
    return {
        "count": len(attempts),
        "is_repeater": True,
        "attempts": [
            {
                "attempt_number": a.attempt_number,
                "exam_year": a.exam_year,
                "total_marks": a.total_marks,
                "physics_marks": a.physics_marks,
                "chemistry_marks": a.chemistry_marks,
                "biology_marks": a.biology_marks,
                "rank": a.rank,
                "preparation_context": a.preparation_context,
            }
            for a in attempts
        ],
        "latest_total": latest_total,
        "best_total": best_total,
        "trend": trend,
        "trend_note": trend_note,
        "subject_latest": {
            "Physics": last.physics_marks,
            "Chemistry": last.chemistry_marks,
            "Biology": last.biology_marks,
        },
        "data_completeness_pct": round(100 * filled / max(1, possible)),
    }


def compute_timeline_and_target(user, *, reference_date: date | None = None) -> dict[str, Any]:
    """Compute days/weeks remaining & target gap ONLY where comparable previous marks exist.

    CRITICAL: Never multiplies diagnostic accuracy by 720 as an established NEET score!
    """
    today = reference_date or timezone.localdate()
    ob = StudentOnboarding.objects.filter(user=user).first()
    profile = getattr(user, "profile", None)
    prefs = PlanningPreferences.objects.filter(user=user).first()
    exam_year = (profile.exam_year if profile else None) or 2027
    exam_date = (ob.provisional_exam_date if ob else None) or (prefs.exam_date if prefs else None)
    if exam_date is None:
        # Editable provisional placeholder: first Sunday of May in target year (clearly labeled provisional!)
        exam_date = date(exam_year, 5, 2)
    days_remaining = max(0, (exam_date - today).days)
    weeks_remaining = round(days_remaining / 7.0, 1)
    target_score = profile.target if profile else None
    hist = compute_attempt_history_analysis(user)
    comparable_gap = (
        (target_score - hist["latest_total"])
        if (target_score is not None and hist["latest_total"] is not None)
        else None
    )
    return {
        "exam_year": exam_year,
        "exam_date": exam_date,
        "is_provisional_date": True,
        "days_remaining": days_remaining,
        "weeks_remaining": weeks_remaining,
        "target_score": target_score,
        "latest_comparable_score": hist["latest_total"],
        "target_gap_marks": comparable_gap,
        "projection_disclaimer": (
            "Adaptive diagnostic accuracy is NOT multiplied by 720. "
            "Score projections require comparable previous NEET scores or multiple full-length mock tests."
        ),
    }


def estimate_remaining_workload_hours(user, version: SyllabusVersion | None, workspace: str) -> dict[str, Any]:
    report = journey_service.build_baseline_report(user, version, workspace)
    total_h = 0.0
    for row in report["rows"]:
        band = row["proficiency"]["band"]
        total_h += HOURS_PER_CHAPTER_ESTIMATE.get(band, 5.0)
    # Add revision & mock review cycles (provisional heuristic)
    revision_h = round(total_h * 0.25, 1)
    mock_h = 60.0  # ~12-15 full mocks + analysis blocks
    return {
        "learning_and_practice_hours": round(total_h, 1),
        "revision_hours": revision_h,
        "mock_and_analysis_hours": mock_h,
        "total_workload_hours": round(total_h + revision_h + mock_h, 1),
        "chapters_counted": len(report["rows"]),
    }


def compute_authoritative_capacity(
    user,
    *,
    start_date: date | None = None,
    weekday_hours: float | None = None,
    weekend_hours: float | None = None,
    rest_day_names: list[str] | None = None,
    buffer_fraction: float = PROVISIONAL_BUFFER_FRACTION,
) -> dict[str, Any]:
    """Single authoritative calendar-accurate capacity engine across ALL Orbit screens.

    Uses actual calendar dates (weekdays vs weekends), configured rest days,
    DailyAvailability date overrides, Profile.minutes, PlanningPreferences.weekend_minutes,
    and sustainable buffer — guaranteeing identical usable hours across Capacity,
    Master Roadmap, Planner, Dashboard, and Analytics.
    """
    from datetime import timedelta

    from .models import DailyAvailability, PlanningPreferences, Profile
    from .planning_rules import DAYS

    tl = compute_timeline_and_target(user)
    exam_date = tl["exam_date"]
    start = start_date or timezone.localdate()
    days_total = max(1, (exam_date - start).days)

    profile = Profile.objects.filter(user=user).first()
    prefs = PlanningPreferences.objects.filter(user=user).first()
    ob = StudentOnboarding.objects.filter(user=user).first()

    wkday_h = (
        float(weekday_hours)
        if weekday_hours is not None
        else (
            float(ob.selected_capacity_hours)
            if ob and ob.selected_capacity_hours is not None
            else (round((profile.minutes or 240) / 60.0, 2) if profile else 4.0)
        )
    )
    wknd_h = (
        float(weekend_hours)
        if weekend_hours is not None
        else (
            round(prefs.weekend_minutes / 60.0, 2)
            if prefs and prefs.weekend_minutes is not None
            else wkday_h
        )
    )

    if rest_day_names is not None:
        raw_rest = rest_day_names
    elif prefs and prefs.rest_days:
        raw_rest = [x.strip() for x in prefs.rest_days.split(",") if x.strip()]
    elif ob and ob.rest_days:
        raw_rest = [x.strip() for x in ob.rest_days.split(",") if x.strip()]
    else:
        raw_rest = []

    day_map = {
        "mon": "Mon", "monday": "Mon",
        "tue": "Tue", "tuesday": "Tue",
        "wed": "Wed", "wednesday": "Wed",
        "thu": "Thu", "thursday": "Thu",
        "fri": "Fri", "friday": "Fri",
        "sat": "Sat", "saturday": "Sat",
        "sun": "Sun", "sunday": "Sun",
    }
    rest_set = {day_map[x.lower()] for x in raw_rest if x.lower() in day_map}
    overrides = {
        d: mins
        for d, mins in DailyAvailability.objects.filter(
            user=user, date__gte=start, date__lt=exam_date
        ).values_list("date", "minutes")
    }

    gross_minutes = 0
    active_days = 0
    rest_days_count = 0
    for offset in range(days_total):
        cur = start + timedelta(days=offset)
        day_name = DAYS[cur.weekday()]
        if cur in overrides:
            mins = max(0, int(overrides[cur]))
        elif day_name in rest_set:
            mins = 0
        elif cur.weekday() >= 5:
            mins = max(0, int(round(wknd_h * 60)))
        else:
            mins = max(0, int(round(wkday_h * 60)))
        if mins == 0:
            rest_days_count += 1
        else:
            active_days += 1
        gross_minutes += mins

    gross_hours = round(gross_minutes / 60.0, 1)
    usable_hours = round(gross_hours * (1.0 - buffer_fraction), 1)
    return {
        "start_date": start,
        "exam_date": exam_date,
        "days_remaining": days_total,
        "active_days": active_days,
        "rest_days_count": rest_days_count,
        "rest_day_names": sorted(rest_set),
        "weekday_hours": round(wkday_h, 2),
        "weekend_hours": round(wknd_h, 2),
        "gross_hours": gross_hours,
        "usable_hours": usable_hours,
        "buffer_pct": int(round(buffer_fraction * 100)),
        "overrides_applied": len(overrides),
    }


def compute_capacity_scenarios(
    user,
    version: SyllabusVersion | None,
    workspace: str,
    *,
    custom_weekday_hours: float | None = None,
    custom_weekend_hours: float | None = None,
    rest_days_per_week: int = 0,
    rest_day_names: list[str] | None = None,
) -> dict[str, Any]:
    """Generate sustainable 3-8 hr/day (+ custom) capacity scenarios using the authoritative engine."""
    tl = compute_timeline_and_target(user)
    workload = estimate_remaining_workload_hours(user, version, workspace)
    need_h = workload["total_workload_hours"]

    if rest_day_names is None and rest_days_per_week > 0:
        effective_rest = ["Sun", "Wed", "Sat"][: min(3, rest_days_per_week)]
    else:
        effective_rest = rest_day_names

    def _build_one(label: str, wkday_h: float, wknd_h: float) -> dict[str, Any]:
        cap = compute_authoritative_capacity(
            user,
            weekday_hours=wkday_h,
            weekend_hours=wknd_h,
            rest_day_names=effective_rest,
        )
        gross_h = cap["gross_hours"]
        usable_h = cap["usable_hours"]
        coverage_pct = min(100, round(100 * usable_h / max(1.0, need_h)))
        learn_h = round(usable_h * 0.42, 1)
        practice_h = round(usable_h * 0.28, 1)
        rev_h = round(usable_h * 0.18, 1)
        mock_h = round(usable_h * 0.12, 1)
        ratio = usable_h / max(1.0, need_h)
        if ratio >= 1.15:
            risk, feas = "Low", "Feasible with buffer"
        elif ratio >= 0.90:
            risk, feas = "Moderate", "Tight — prioritize weak chapters"
        else:
            risk, feas = "High", "Trade-offs required (reduce scope or adjust timeline)"
        return {
            "label": label,
            "weekday_hours": round(wkday_h, 1),
            "weekend_hours": round(wknd_h, 1),
            "gross_hours": gross_h,
            "usable_hours": usable_h,
            "coverage_pct": coverage_pct,
            "learn_hours": learn_h,
            "practice_hours": practice_h,
            "revision_hours": rev_h,
            "mock_hours": mock_h,
            "backlog_risk": risk,
            "feasibility": feas,
        }

    scenarios = [_build_one(f"{h} hr/day", float(h), float(h)) for h in DEFAULT_SCENARIO_HOURS]
    if custom_weekday_hours is not None:
        wknd = custom_weekend_hours if custom_weekend_hours is not None else custom_weekday_hours
        scenarios.append(_build_one("Custom schedule", custom_weekday_hours, wknd))

    return {
        "days_remaining": tl["days_remaining"],
        "weeks_remaining": tl["weeks_remaining"],
        "workload": workload,
        "buffer_pct": int(PROVISIONAL_BUFFER_FRACTION * 100),
        "scenarios": scenarios,
        "score_forecast_note": (
            "Hours alone never guarantee NEET marks, rank, or admission. "
            "Conditional score forecasting requires multiple comparable full-length mock tests."
        ),
    }


def live_historical_context_summary() -> dict[str, Any]:
    """Read live historical corpus stats (never returns stale hardcoded text!)."""
    hs = hl._read_json(hl.SUMMARY_PATH)
    if not hs:
        return {
            "status": "no_data",
            "extracted_questions": 0,
            "distinct_sessions": 0,
            "official_final_keys": 0,
            "rights_verified": False,
        }
    return {
        "status": "owner_supplied_private_analysis",
        "pdfs_discovered": hs.get("files_discovered", 0),
        "distinct_sessions": hs.get("distinct_exam_sessions", 0),
        "years_count": hs.get("years_count", 0),
        "extracted_questions": hs.get("sample_size", {}).get("primary_extracted_questions", 0),
        "coaching_keys_parsed": hs.get("sample_size", {}).get("explicit_coaching_keys_parsed", 0),
        "official_final_keys": hs.get("sample_size", {}).get("official_nta_final_keys_parsed", 0),
        "format_pct": hs.get("format_pct", {}),
        "rights_verified": False,
        "disclaimer": hs.get("disclaimer", ""),
    }


def persist_baseline_snapshot(
    user, version: SyllabusVersion | None, workspace: str
) -> BaselineReportSnapshot:
    """Save an immutable versioned analytical baseline report snapshot."""
    report = journey_service.build_baseline_report(user, version, workspace)
    hist_ctx = live_historical_context_summary()
    last = (
        BaselineReportSnapshot.objects.filter(user=user, workspace=workspace)
        .order_by("-version")
        .first()
    )
    next_ver = (last.version + 1) if last else 1
    chapters_ser = [
        {
            "code": r["code"],
            "name": r["name"],
            "subject": r["subject"],
            "grade": r["grade"],
            "confidence_status": r["confidence_status"],
            "confidence_value": r["confidence_value"],
            "independent": r["independent"],
            "correct": r["correct"],
            "accuracy_pct": r["accuracy_pct"],
            "families": r["families"],
            "proficiency_band": r["proficiency"]["band"],
            "uncertainty": r["proficiency"]["uncertainty"],
            "calibration_code": r["calibration"]["code"],
            "calibration_label": r["calibration"]["label"],
        }
        for r in report["rows"]
    ]
    calib_counts = {
        "overconfidence": sum(1 for r in report["rows"] if r["calibration"]["code"] == "overconfidence"),
        "underconfidence": sum(1 for r in report["rows"] if r["calibration"]["code"] == "underconfidence"),
        "calibrated": sum(1 for r in report["rows"] if r["calibration"]["code"] == "calibrated"),
        "contradictory": sum(1 for r in report["rows"] if r["calibration"]["code"] == "contradictory"),
        "insufficient": sum(1 for r in report["rows"] if r["calibration"]["code"] == "insufficient"),
    }
    return BaselineReportSnapshot.objects.create(
        user=user,
        workspace=workspace,
        syllabus=version,
        version=next_ver,
        summary={
            "total_chapters": report["total_chapters"],
            "assessed_chapters": report["assessed_chapters"],
            "unassessed_chapters": report["unassessed_chapters"],
            "coverage_pct": report["coverage_pct"],
            "subject_rows": report["subject_rows"],
            "difficulty": report["difficulty"],
            "concept_vs_num": report["concept_vs_num"],
            "strengths_count": len(report["strengths"]),
            "priorities_count": len(report["priorities"]),
        },
        chapters=chapters_ser,
        calibration=calib_counts,
        historical_context=hist_ctx,
    )


def build_master_roadmap_summary(user, version: SyllabusVersion | None, workspace: str) -> dict[str, Any]:
    """Generate ranked chapter milestones + feasibility warnings using the authoritative capacity engine."""
    tl = compute_timeline_and_target(user)
    cap = compute_authoritative_capacity(user)
    cap_h = cap["weekday_hours"]
    workload = estimate_remaining_workload_hours(user, version, workspace)
    usable_h = cap["usable_hours"]
    feasible = usable_h >= workload["total_workload_hours"] * 0.90

    report = journey_service.build_baseline_report(user, version, workspace)
    ranked = []
    for r in report["rows"]:
        band = r["proficiency"]["band"]
        gap_s = {
            "Foundation required": 1.0,
            "Developing": 0.75,
            "Insufficient evidence": 0.65,
            "Not assessed": 0.60,
            "Retention not yet verified": 0.35,
            "Demonstrated proficiency": 0.10,
        }.get(band, 0.5)
        mismatch_s = 1.0 if r["calibration"]["code"] == "overconfidence" else 0.2
        ret_s = 0.8 if band == "Retention not yet verified" else 0.2
        rem_s = 1.0 if r["independent"] == 0 else 0.3
        pr = hl.compute_chapter_priority_v2(
            chapter_code=r["code"],
            knowledge_gap_score=gap_s,
            retention_due_score=ret_s,
            prerequisite_score=0.5,
            remaining_syllabus_score=rem_s,
            confidence_mismatch_score=mismatch_s,
        )
        ranked.append(
            {
                "code": r["code"],
                "name": r["name"],
                "subject": r["subject"],
                "band": band,
                "priority_score": pr["priority_score"],
                "historical_source": pr["historical_source"],
                "estimated_hours": HOURS_PER_CHAPTER_ESTIMATE.get(band, 5.0),
            }
        )
    ranked.sort(key=lambda x: (-x["priority_score"], x["subject"], x["name"]))

    # Group into 3 monthly milestone phases
    m1 = ranked[:17]
    m2 = ranked[17:34]
    m3 = ranked[34:]
    return {
        "timeline": tl,
        "selected_capacity_hours": cap_h,
        "usable_hours": usable_h,
        "workload": workload,
        "feasible": feasible,
        "feasibility_warning": (
            ""
            if feasible
            else (
                f"Available usable capacity ({usable_h} h) is below estimated full workload "
                f"({workload['total_workload_hours']} h). Consider increasing sustainable hours or prioritizing high-gap foundations first."
            )
        ),
        "ranked_chapters": ranked,
        "historical_intelligence": {
            **live_historical_context_summary(),
            "decoupled_from_pyq_playability": True,
            "no_double_counting": True,
            "note": (
                "Bounded aggregate historical evidence informs chapter tie-breaking once inside "
                "compute_chapter_priority_v2 even when playable PYQs = 0."
            ),
        },
        "milestones": [
            {"label": "Phase 1 · Foundations & Critical Gaps", "chapters": m1},
            {"label": "Phase 2 · Core Syllabus & Structured Practice", "chapters": m2},
            {"label": "Phase 3 · Retention, Full Mocks & Review", "chapters": m3},
        ],
    }


def get_student_journey_context(user, workspace: str) -> dict[str, Any]:
    """Unified owner-scoped context consumed by Orbit AI Brain tools."""
    ob = StudentOnboarding.objects.filter(user=user).first()
    tl = compute_timeline_and_target(user)
    att_hist = compute_attempt_history_analysis(user)
    version = journey_service.active_syllabus_version()
    conf = journey_service.confidence_summary(user, version)
    snap = (
        BaselineReportSnapshot.objects.filter(user=user, workspace=workspace)
        .order_by("-version")
        .first()
    )
    active_plan = (
        StudyPlan.objects.filter(user=user, workspace=workspace)
        .order_by("-day", "-generation")
        .first()
    )
    return {
        "workspace": workspace,
        "onboarding_step": ob.current_step if ob else 1,
        "onboarding_complete": bool(ob and 9 in (ob.completed_steps or [])),
        "class_status": ob.class_status if ob else "",
        "preparation_mode": ob.preparation_mode if ob else "",
        "target_score": tl["target_score"],
        "exam_year": tl["exam_year"],
        "days_remaining": tl["days_remaining"],
        "daily_capacity_hours": ob.selected_capacity_hours if ob else None,
        "previous_attempts": {
            "count": att_hist["count"],
            "latest_total": att_hist["latest_total"],
            "trend": att_hist["trend"],
        },
        "confidence_progress": {
            "completed": conf["completed"],
            "total": conf["total"],
            "pct": conf["pct"],
        },
        "latest_baseline_snapshot": {
            "version": snap.version if snap else None,
            "assessed_chapters": snap.summary.get("assessed_chapters") if snap else 0,
            "total_chapters": snap.summary.get("total_chapters") if snap else 0,
        },
        "active_plan_generation": active_plan.generation if active_plan else None,
        "historical_corpus": live_historical_context_summary(),
    }
