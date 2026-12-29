"""Complete student journey orchestration: onboarding, full-syllabus confidence,
versioned adaptive diagnostic blueprint, chapter proficiency & calibration,
roadmap proposal integration, and unified Continue Learning action.

Reuses Orbit's authoritative Attempt, Mistake, DiagnosticSession, SyllabusVersion,
SyllabusNode, Mastery, Revision, and StudyPlan engines without creating a
competing scheduler or bypassing academic approval gates.
"""

from __future__ import annotations

from collections import defaultdict

from django.core.exceptions import ValidationError

from . import content, engine, planner
from .models import (
    Attempt,
    ChapterConfidence,
    DiagnosticBlueprint,
    DiagnosticSession,
    PlanningPreferences,
    StudentOnboarding,
    SyllabusNode,
    SyllabusVersion,
)

CANONICAL_SUBJECTS = ("Physics", "Chemistry", "Biology")

# Provisional difficulty bands (L1–L4) until empirical response calibration exists.
DIFFICULTY_BANDS = {
    "Easy": "L1",
    "Medium": "L2",
    "Hard": "L3",
    "Challenging": "L3",
    "Multi-concept": "L4",
    "Unknown": "L2",
}


def get_or_create_onboarding(user) -> StudentOnboarding:
    obj, _ = StudentOnboarding.objects.get_or_create(
        user=user, defaults={"current_step": 1, "completed_steps": []}
    )
    return obj


def mark_step_complete(user, step: int) -> StudentOnboarding:
    ob = get_or_create_onboarding(user)
    done = sorted(
        {int(x) for x in (ob.completed_steps or []) if 1 <= int(x) <= 9} | {step}
    )
    ob.completed_steps = done
    next_incomplete = next((s for s in range(1, 10) if s not in done), 9)
    ob.current_step = next_incomplete
    ob.save(update_fields=["completed_steps", "current_step", "updated"])
    return ob


def active_syllabus_version(
    preferred_code: str | None = None,
) -> SyllabusVersion | None:
    """Return latest verified/provisional canonical syllabus version (never hardcodes demo lists)."""
    qs = SyllabusVersion.objects.all()
    if preferred_code:
        v = qs.filter(code=preferred_code).first()
        if v:
            return v
    for state in ("Official", "Provisional", "Draft"):
        v = qs.filter(state=state).order_by("-year", "-created").first()
        if v:
            return v
    return None


def syllabus_chapters(version: SyllabusVersion | None) -> list[SyllabusNode]:
    """Return ALL canonical Chapter nodes ordered by subject -> unit -> position -> name."""
    if not version:
        return []
    return list(
        SyllabusNode.objects.filter(
            version=version, kind="Chapter", active=True, subject__in=CANONICAL_SUBJECTS
        )
        .select_related("parent")
        .order_by("subject", "position", "name", "code")
    )


def chapter_concept_ids(version: SyllabusVersion, chapter: SyllabusNode) -> list[str]:
    """Collect all Concept codes mapped beneath a canonical Chapter node."""
    topics = list(
        SyllabusNode.objects.filter(
            version=version, parent=chapter, kind="Topic"
        ).values_list("pk", flat=True)
    )
    return list(
        SyllabusNode.objects.filter(
            version=version,
            parent_id__in=topics,
            kind="Concept",
            concept__isnull=False,
        ).values_list("concept_id", flat=True)
    )


def save_chapter_confidence(
    *,
    user,
    version: SyllabusVersion,
    node: SyllabusNode,
    status: str,
    confidence: int | None,
    study_state: str = "not_started",
) -> ChapterConfidence:
    """Persist subjective confidence strictly distinguishing unanswered/not_studied/unsure/0%."""
    if node.version_id != version.pk or node.kind != "Chapter":
        raise ValidationError("Invalid chapter node for this syllabus version.")
    if status not in {"unanswered", "not_studied", "unsure", "rated"}:
        raise ValidationError("Invalid confidence status.")
    if study_state not in {
        "not_started",
        "forgotten",
        "studying",
        "partial",
        "revising",
        "completed",
    }:
        raise ValidationError("Invalid study state.")
    if status == "rated":
        if (
            confidence is None
            or type(confidence) is not int
            or not (0 <= confidence <= 100)
        ):
            raise ValidationError("Provide an explicit 0–100 integer confidence value.")
        conf_val = confidence
    else:
        # Critical invariant: unanswered / not_studied / unsure NEVER become 0%!
        conf_val = None
    rec, _ = ChapterConfidence.objects.update_or_create(
        user=user,
        syllabus=version,
        node=node,
        defaults={"status": status, "confidence": conf_val, "study_state": study_state},
    )
    return rec


def confidence_summary(user, version: SyllabusVersion | None) -> dict:
    """Return subject-wise and overall chapter confidence completion indicators."""
    chapters = syllabus_chapters(version)
    if not version or not chapters:
        return {
            "version": version,
            "total": 0,
            "completed": 0,
            "pct": 0,
            "all_done": False,
            "subjects": {},
            "rows": [],
            "remaining": 0,
        }
    saved = {
        r.node_id: r
        for r in ChapterConfidence.objects.filter(user=user, syllabus=version)
    }
    by_subj: dict[str, dict] = {
        s: {
            "total": 0,
            "completed": 0,
            "rated": 0,
            "not_studied": 0,
            "unsure": 0,
            "rows": [],
        }
        for s in CANONICAL_SUBJECTS
    }
    rows = []
    for ch in chapters:
        rec = saved.get(ch.pk)
        status = rec.status if rec else "unanswered"
        conf = rec.confidence if rec else None
        study_state = rec.study_state if rec else "not_started"
        item = {
            "node": ch,
            "code": ch.code,
            "name": ch.name,
            "subject": ch.subject,
            "grade": ch.grade,
            "strand": ch.strand,
            "unit_name": ch.parent.name if ch.parent else "",
            "status": status,
            "confidence": conf,
            "study_state": study_state,
            "answered": status != "unanswered",
        }
        rows.append(item)
        sb = by_subj[ch.subject]
        sb["total"] += 1
        sb["rows"].append(item)
        if status != "unanswered":
            sb["completed"] += 1
            sb[status] += 1

    completed = sum(sb["completed"] for sb in by_subj.values())
    total = len(chapters)
    for sb in by_subj.values():
        sb["remaining"] = sb["total"] - sb["completed"]
        sb["pct"] = round(100 * sb["completed"] / sb["total"]) if sb["total"] else 0

    return {
        "version": version,
        "total": total,
        "completed": completed,
        "remaining": total - completed,
        "pct": round(100 * completed / total) if total else 0,
        "all_done": total > 0 and completed == total,
        "subjects": by_subj,
        "rows": rows,
    }


def confidence_difficulty_tier(status: str, confidence: int | None) -> dict:
    """Map subjective chapter confidence to initial diagnostic difficulty strategy (provisional).

    Never skips high-confidence chapters! Always verifies independently.
    """
    if status in {"not_studied", "unsure"} or confidence is None:
        return {
            "target_tiers": ["L1"],
            "strategy": "accessible_foundation",
            "label": "Accessible NEET foundation (not penalized)",
            "min_items": 1,
        }
    if confidence < 40:
        return {
            "target_tiers": ["L1"],
            "strategy": "foundation_entry",
            "label": "Foundation check with adaptive step-up",
            "min_items": 1,
        }
    if confidence < 70:
        return {
            "target_tiers": ["L1", "L2"],
            "strategy": "standard_application",
            "label": "Foundation & standard NEET application",
            "min_items": 1,
        }
    if confidence < 85:
        return {
            "target_tiers": ["L2", "L3"],
            "strategy": "verification_standard_challenging",
            "label": "Independent verification (standard & challenging)",
            "min_items": 1,
        }
    return {
        "target_tiers": ["L2", "L3", "L4"],
        "strategy": "independent_high_confidence_verification",
        "label": "Independent verification (never skipped)",
        "min_items": 1,
    }


def adaptive_next_difficulty(
    *,
    chapter_status: str,
    chapter_confidence: int | None,
    last_correct: bool | None,
    last_tier: str,
    recent_misses: int,
) -> dict:
    """Stage B/C adaptive rule: strong low-conf steps up; repeated high-conf misses probe foundations."""
    if last_correct is True and (
        chapter_status in {"not_studied", "unsure"}
        or (chapter_confidence is not None and chapter_confidence < 50)
    ):
        next_tier = {"L1": "L2", "L2": "L3", "L3": "L4"}.get(last_tier, "L3")
        return {
            "next_tier": next_tier,
            "action": "step_up_verification",
            "reason": "Strong independent answer on low-confidence chapter — stepping up difficulty.",
        }
    if last_correct is False and recent_misses >= 2:
        return {
            "next_tier": "L1",
            "action": "prerequisite_investigation",
            "reason": "Repeated misses detected — investigate foundational prerequisites.",
        }
    if last_correct is False:
        next_tier = {"L4": "L3", "L3": "L2", "L2": "L1"}.get(last_tier, "L1")
        return {
            "next_tier": next_tier,
            "action": "confirm_or_remediate",
            "reason": "Incorrect answer — follow up with a fresh family to distinguish slip vs gap.",
        }
    return {
        "next_tier": last_tier,
        "action": "continue_screening",
        "reason": "Proceed to next unassessed chapter/objective.",
    }


def ensure_blueprint(version: SyllabusVersion | None) -> DiagnosticBlueprint:
    """Return a versioned full-syllabus diagnostic blueprint (provisional engineering rules).

    Read-first so least-privilege runtime roles (SELECT-only on DiagnosticBlueprint)
    never hit InsufficientPrivilege. Persists only when the role is allowed to insert.
    """
    from django.db import DatabaseError, transaction

    slug = f"bp-{version.code}" if version else "bp-pilot-default"
    existing = DiagnosticBlueprint.objects.filter(version=slug).first()
    if existing is not None:
        return existing

    defaults = {
        "syllabus": version,
        "label": "Provisional Full-Syllabus Diagnostic Blueprint (v1)",
        "academic_ready": False,
        "config": {
            "stages": [
                "STAGE A: Broad syllabus screening (all eligible chapters, never skip high confidence)",
                "STAGE B: Adaptive confirmation (confidence-driven difficulty L1–L4, fresh families)",
                "STAGE C: Prerequisite investigation (direct reviewed foundation edges)",
                "STAGE D: Baseline finalization (chapter proficiency bands + uncertainty)",
            ],
            "max_questions_per_sitting": 25,
            "recommended_break_minutes": 10,
            "difficulty_tiers": ["L1", "L2", "L3", "L4"],
            "stopping_rules": {
                "min_independent_families_for_band": 2,
                "max_stage_a_per_chapter": 1,
                "max_confirmation_per_chapter": 2,
                "max_prerequisite_probes": 1,
            },
            "provisional_disclaimer": (
                "Engineering heuristics only — not empirically calibrated or specialist-approved."
            ),
        },
    }
    try:
        with transaction.atomic():
            bp, _ = DiagnosticBlueprint.objects.get_or_create(
                version=slug,
                defaults=defaults,
            )
            return bp
    except DatabaseError:
        return DiagnosticBlueprint(version=slug, **defaults)


def build_chapter_blueprint_plan(
    user, version: SyllabusVersion | None, workspace: str = "Demo"
) -> dict:
    """Build deterministic Stage A coverage matrix showing eligible vs missing inventory honestly."""
    chapters = syllabus_chapters(version)
    conf_map = (
        {
            r.node_id: r
            for r in ChapterConfidence.objects.filter(user=user, syllabus=version)
        }
        if version
        else {}
    )
    eligible_qs = content.inventory(
        workspace, user, purposes=("Diagnostic", "Practice")
    )
    eligible_by_concept: dict[str, set[str]] = defaultdict(set)
    for cid, fam in eligible_qs.values_list("concept_id", "family"):
        eligible_by_concept[cid].add(fam)

    entries = []
    covered_chapters = 0
    missing_chapters = 0
    for ch in chapters:
        cids = chapter_concept_ids(version, ch)
        fams = set()
        for cid in cids:
            fams.update(eligible_by_concept.get(cid, set()))
        conf = conf_map.get(ch.pk)
        c_status = conf.status if conf else "unanswered"
        c_val = conf.confidence if conf else None
        strategy = confidence_difficulty_tier(c_status, c_val)
        eligible = len(fams) > 0
        if eligible:
            covered_chapters += 1
        else:
            missing_chapters += 1
        entries.append(
            {
                "node": ch,
                "code": ch.code,
                "name": ch.name,
                "subject": ch.subject,
                "grade": ch.grade,
                "confidence_status": c_status,
                "confidence_value": c_val,
                "strategy": strategy,
                "concept_count": len(cids),
                "eligible_families": len(fams),
                "has_eligible_inventory": eligible,
                "coverage_note": (
                    f"{len(fams)} fresh independent families available"
                    if eligible
                    else "Coverage limitation: 0 approved/eligible questions in this workspace"
                ),
            }
        )
    return {
        "blueprint": ensure_blueprint(version),
        "workspace": workspace,
        "total_chapters": len(chapters),
        "covered_chapters": covered_chapters,
        "missing_chapters": missing_chapters,
        "entries": entries,
    }


def calibrate_confidence(
    conf_status: str,
    conf_value: int | None,
    independent_count: int,
    correct_count: int,
    families: int,
) -> dict:
    """Compare subjective chapter confidence vs eligible independent outcomes."""
    if families < 1 or independent_count < 1:
        return {
            "label": "Insufficient evidence",
            "note": "No eligible independent responses yet.",
            "code": "insufficient",
        }
    if conf_status in {"unanswered", "not_studied", "unsure"} or conf_value is None:
        return {
            "label": "Insufficient evidence",
            "note": "No numeric self-confidence rated for comparison.",
            "code": "insufficient",
        }
    if families < 2:
        return {
            "label": "Insufficient evidence",
            "note": "At least 2 independent families are needed before calibration labels.",
            "code": "insufficient",
        }
    acc = 100.0 * correct_count / independent_count
    diff = conf_value - acc
    if conf_value >= 70 and acc < 50:
        return {
            "label": "Possible overconfidence",
            "note": f"Rated {conf_value}% vs {round(acc)}% across {families} families. Verify basics.",
            "code": "overconfidence",
        }
    if conf_value <= 40 and acc >= 75:
        return {
            "label": "Possible underconfidence",
            "note": f"Rated {conf_value}% vs {round(acc)}% across {families} families. Ready for harder checks.",
            "code": "underconfidence",
        }
    if abs(diff) <= 25:
        return {
            "label": "Well-calibrated confidence",
            "note": f"Self-rating ({conf_value}%) aligns broadly with observed accuracy ({round(acc)}%).",
            "code": "calibrated",
        }
    return {
        "label": "Contradictory performance",
        "note": f"Self-rating ({conf_value}%) diverges from observed accuracy ({round(acc)}%). Recheck.",
        "code": "contradictory",
    }


def estimate_chapter_proficiency(
    *,
    independent_count: int,
    correct_count: int,
    families: int,
    delayed_passed: int,
    has_eligible_inventory: bool,
) -> dict:
    """Evidence-based provisional proficiency band (never claims mastery from sparse/same-family data)."""
    if independent_count == 0:
        return {
            "band": "Not assessed",
            "uncertainty": "No independent responses yet."
            + ("" if has_eligible_inventory else " Eligible inventory unavailable."),
            "priority": "High" if has_eligible_inventory else "Blocked (no inventory)",
        }
    if families < 2:
        return {
            "band": "Insufficient evidence",
            "uncertainty": f"Only {families} independent family attempted — cannot estimate proficiency reliably.",
            "priority": "Medium",
        }
    acc = correct_count / independent_count
    if acc < 0.45:
        return {
            "band": "Foundation required",
            "uncertainty": f"{correct_count}/{independent_count} across {families} families (wide uncertainty).",
            "priority": "Critical",
        }
    if acc < 0.75:
        return {
            "band": "Developing",
            "uncertainty": f"{correct_count}/{independent_count} across {families} families.",
            "priority": "High",
        }
    if delayed_passed >= 1:
        return {
            "band": "Demonstrated proficiency",
            "uncertainty": f"{correct_count}/{independent_count} across {families} families + {delayed_passed} delayed check(s).",
            "priority": "Maintain",
        }
    return {
        "band": "Retention not yet verified",
        "uncertainty": f"{correct_count}/{independent_count} across {families} families; delayed check pending.",
        "priority": "Schedule retention",
    }


def build_baseline_report(
    user, version: SyllabusVersion | None, workspace: str = "Demo"
) -> dict:
    """Produce full chapter-wise academic baseline comparing confidence vs assessed evidence."""
    chapters = syllabus_chapters(version)
    conf_map = (
        {
            r.node_id: r
            for r in ChapterConfidence.objects.filter(user=user, syllabus=version)
        }
        if version
        else {}
    )
    eligible_qs = content.inventory(
        workspace, user, purposes=("Diagnostic", "Practice")
    )
    eligible_by_concept: dict[str, set[str]] = defaultdict(set)
    for cid, fam in eligible_qs.values_list("concept_id", "family"):
        eligible_by_concept[cid].add(fam)

    # Load all submitted valid independent attempts in this workspace (excludes Guided/invalid!)
    attempts = list(
        Attempt.objects.filter(
            user=user, workspace=workspace, submitted__isnull=False, invalid=False
        )
        .select_related("question")
        .order_by("submitted", "pk")
    )
    ind_by_concept: dict[str, list[Attempt]] = defaultdict(list)
    for a in attempts:
        if a.independent and a.question.purpose != "Guided":
            ind_by_concept[a.question.concept_id].append(a)

    rows = []
    strengths = []
    priorities = []
    by_subject: dict[str, dict] = {
        s: {
            "total": 0,
            "assessed": 0,
            "independent": 0,
            "correct": 0,
            "families": set(),
        }
        for s in CANONICAL_SUBJECTS
    }
    by_difficulty: dict[str, dict] = defaultdict(lambda: {"attempts": 0, "correct": 0})
    concept_vs_num = {"conceptual": {"n": 0, "ok": 0}, "numerical": {"n": 0, "ok": 0}}

    for ch in chapters:
        cids = chapter_concept_ids(version, ch)
        ch_attempts: list[Attempt] = []
        avail_fams: set[str] = set()
        for cid in cids:
            ch_attempts.extend(ind_by_concept.get(cid, []))
            avail_fams.update(eligible_by_concept.get(cid, set()))

        ind_n = len(ch_attempts)
        ok_n = sum(1 for a in ch_attempts if a.correct is True)
        fams = {a.family for a in ch_attempts}
        delayed_ok = sum(
            1
            for a in ch_attempts
            if a.question.purpose == "Retention" and a.correct is True
        )
        diffs = sorted(
            {DIFFICULTY_BANDS.get(a.question.difficulty, "L2") for a in ch_attempts}
        )
        for a in ch_attempts:
            tier = DIFFICULTY_BANDS.get(a.question.difficulty, "L2")
            by_difficulty[tier]["attempts"] += 1
            if a.correct is True:
                by_difficulty[tier]["correct"] += 1
            bucket = (
                "numerical"
                if "calc" in (a.question.skill or "").lower()
                or "numer" in (a.question.skill or "").lower()
                else "conceptual"
            )
            concept_vs_num[bucket]["n"] += 1
            if a.correct is True:
                concept_vs_num[bucket]["ok"] += 1

        conf = conf_map.get(ch.pk)
        c_status = conf.status if conf else "unanswered"
        c_val = conf.confidence if conf else None
        prof = estimate_chapter_proficiency(
            independent_count=ind_n,
            correct_count=ok_n,
            families=len(fams),
            delayed_passed=delayed_ok,
            has_eligible_inventory=bool(avail_fams) or ind_n > 0,
        )
        calib = calibrate_confidence(c_status, c_val, ind_n, ok_n, len(fams))
        entry = {
            "node": ch,
            "code": ch.code,
            "name": ch.name,
            "subject": ch.subject,
            "grade": ch.grade,
            "confidence_status": c_status,
            "confidence_value": c_val,
            "study_state": conf.study_state if conf else "not_started",
            "independent": ind_n,
            "correct": ok_n,
            "accuracy_pct": round(100 * ok_n / ind_n) if ind_n else None,
            "families": len(fams),
            "difficulty_tiers": diffs,
            "proficiency": prof,
            "calibration": calib,
            "available_families": len(avail_fams),
        }
        rows.append(entry)
        sb = by_subject[ch.subject]
        sb["total"] += 1
        if ind_n > 0:
            sb["assessed"] += 1
            sb["independent"] += ind_n
            sb["correct"] += ok_n
            sb["families"].update(fams)
        if prof["band"] in {"Demonstrated proficiency", "Retention not yet verified"}:
            strengths.append(entry)
        elif (
            prof["band"] in {"Foundation required", "Developing"}
            or calib["code"] == "overconfidence"
        ):
            priorities.append(entry)

    assessed_total = sum(1 for r in rows if r["independent"] > 0)
    subject_rows = [
        {
            "subject": s,
            "total": d["total"],
            "assessed": d["assessed"],
            "independent": d["independent"],
            "correct": d["correct"],
            "accuracy_pct": round(100 * d["correct"] / d["independent"])
            if d["independent"]
            else None,
            "families": len(d["families"]),
        }
        for s, d in by_subject.items()
    ]
    return {
        "version": version,
        "workspace": workspace,
        "total_chapters": len(rows),
        "assessed_chapters": assessed_total,
        "unassessed_chapters": len(rows) - assessed_total,
        "coverage_pct": round(100 * assessed_total / len(rows)) if rows else 0,
        "rows": rows,
        "subject_rows": subject_rows,
        "strengths": strengths,
        "priorities": priorities,
        "difficulty": dict(sorted(by_difficulty.items())),
        "concept_vs_num": concept_vs_num,
        "historical_status": "owner_supplied_private_analysis_unverified_keys",
    }


def continue_learning(user, workspace: str = "Demo") -> dict:
    """Unified Continue Learning orchestrator reusing authoritative engines.

    Priority order:
    1. Active/unfinished single attempt -> resume immediately.
    2. Active/paused diagnostic session -> resume diagnostic.
    3. Pending onboarding (new accounts only, unless dismissed).
    4. Highest-priority actionable item from authoritative engine.queue()
       (due retention -> correction/retest -> investigation -> diagnostic).
    5. Confirmed StudyPlan open block -> /planner/.
    6. Fallback -> Ask AI Tutor or Explore Learn.
    """
    open_attempt = (
        Attempt.objects.filter(user=user, submitted=None).order_by("-started").first()
    )
    if open_attempt:
        return {
            "kind": "resume_attempt",
            "title": f"Resume {open_attempt.question.concept.name}",
            "reason": "You have an unfinished question saved.",
            "cta": "Resume check →",
            "url": f"/quiz/{open_attempt.pk}/",
        }

    open_diag = (
        DiagnosticSession.objects.filter(user=user, ended=None)
        .order_by("-started")
        .first()
    )
    if open_diag:
        return {
            "kind": "resume_diagnostic",
            "title": f"Resume {open_diag.title}",
            "reason": f"Diagnostic stage {open_diag.stage} of 3 is saved ({open_diag.state}).",
            "cta": "Resume diagnostic →",
            "url": f"/diagnostics/{open_diag.pk}/",
        }

    ob = StudentOnboarding.objects.filter(user=user).first()
    if ob and not ob.dismissed_for_legacy and 9 not in (ob.completed_steps or []):
        step_urls = {
            1: ("/onboarding/profile/", "Complete your academic profile"),
            2: ("/onboarding/attempts/", "Record previous NEET attempts"),
            3: ("/onboarding/confidence/", "Rate chapter-wise confidence"),
            4: ("/onboarding/diagnostic/", "Start your full-syllabus diagnostic"),
            5: ("/baseline/", "Review your baseline report"),
            6: ("/onboarding/target/", "Set your target score & timeline"),
            7: ("/onboarding/capacity/", "Choose sustainable study capacity"),
            8: ("/onboarding/roadmap/", "Confirm your master roadmap"),
        }
        url, label = step_urls.get(
            ob.current_step, ("/onboarding/", "Continue onboarding")
        )
        return {
            "kind": "onboarding",
            "title": label,
            "reason": f"Onboarding step {ob.current_step} of 8 is waiting.",
            "cta": "Continue setup →",
            "url": url,
        }

    rows = engine.queue(user, workspace)
    if rows:
        top = rows[0]
        if top.get("mode"):
            return {
                "kind": f"queue_{top['mode'].lower()}",
                "title": f"{top['mode']}: {top['concept'].name}",
                "reason": top["reason"],
                "cta": f"Start {top['mode'].lower()} →",
                "url": "/review/" if top["mode"] == "Retest" else "/practice/",
            }

    if user.studyplan_set.filter(workspace=workspace).exists():
        return {
            "kind": "planner",
            "title": "Follow today's confirmed plan",
            "reason": "Continue your next scheduled study block.",
            "cta": "Open Planner →",
            "url": "/planner/",
        }

    return {
        "kind": "explore",
        "title": "Explore concepts or ask AI Tutor",
        "reason": "No urgent checks due right now — pick a topic to learn.",
        "cta": "Open Learn →",
        "url": "/map/",
    }


def build_roadmap_preview(user, workspace: str = "Demo") -> dict:
    """Delegate roadmap generation strictly to existing study.planner (no duplicate scheduler!)."""
    plan_data = planner.build(user, workspace)
    prefs, _ = PlanningPreferences.objects.get_or_create(user=user)
    return {"plan_data": plan_data, "preferences": prefs}
