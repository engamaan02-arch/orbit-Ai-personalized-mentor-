"""Controlled internal tool registry for the Unified Orbit AI Brain.

Wraps existing authoritative Orbit services with typed specs, strict permission &
workspace checks, owner isolation, data classification, bounded result sizes,
and zero arbitrary execution.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from study import diagnostics, mastery, revision
from study.models import (
    Attempt,
    CoachingActivity,
    Concept,
    Dependency,
    Mistake,
    StudyPlan,
)

from . import academic_tools, mentor_memory, question_predictor
from .gateway import validate_owner
from .providers import DataClass, Failure, enabled

MAX_TOOLS_PER_TURN = 6
MAX_RESULT_BYTES = 16384


@dataclass(frozen=True)
class ToolSpec:
    name: str
    category: str  # read_only | recommendation | proposal | confirmed_mutation
    data_class: DataClass
    description: str
    requires_staff: bool
    allowed_args: frozenset[str]
    max_items: int
    handler: Callable[..., dict[str, Any]]


def _pack_records(filename: str) -> list[dict[str, Any]]:
    from .data_paths import resolve_data_file

    path = resolve_data_file(filename, f".audit/content-staging/json-packs/{filename}")
    if not path.is_file():
        return []
    try:
        return list(json.loads(path.read_text(encoding="utf-8")).get("records", []))
    except (OSError, ValueError):
        return []


def _t_search_knowledge(user, workspace: str, **kwargs) -> dict[str, Any]:
    q = str(kwargs.get("query", "")).strip()[:500]
    limit = max(1, min(6, int(kwargs.get("limit", 4))))
    filters = {}
    if kwargs.get("concept_id"):
        filters["concept_id"] = str(kwargs["concept_id"])[:40]
    if kwargs.get("subject") in ("Physics", "Chemistry", "Biology"):
        filters["subject"] = kwargs["subject"]
    return academic_tools.search_academic_content(
        user, workspace, q, limit=limit, **filters
    )


def _t_get_concept(user, workspace: str, **kwargs) -> dict[str, Any]:
    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    if not cid:
        return {"status": "invalid", "concept": None}
    return academic_tools.get_concept(user, workspace, cid)


def _t_get_prerequisites(user, workspace: str, **kwargs) -> dict[str, Any]:
    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    if not cid:
        return {
            "status": "ok",
            "workspace": workspace,
            "edges": [],
            "note": "Specify a concept_id.",
        }
    return academic_tools.get_prerequisites(user, workspace, cid)


def _t_get_formulas(user, workspace: str, **kwargs) -> dict[str, Any]:
    q = str(kwargs.get("query", "")).strip()[:300]
    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    # Live authorized chunk formula search first
    live = academic_tools.search_formulas(
        user, workspace, q or cid or "formula", limit=4
    )
    # Pending staged formula metadata is staff-only (never leaks into student Reviewed!)
    staged = []
    if user.is_staff:
        recs = _pack_records("formulas-phase5e3-rich.json") or _pack_records(
            "formulas-phase5e3.json"
        )
        low_q = q.casefold()
        for r in recs:
            if (cid and r.get("concept_id") == cid) or (
                low_q
                and any(
                    t in (r.get("name", "") + " " + r.get("expression", "")).casefold()
                    for t in low_q.split()
                    if len(t) >= 3
                )
            ):
                staged.append(
                    {
                        "id": r.get("id"),
                        "concept_id": r.get("concept_id"),
                        "name": r.get("name"),
                        "expression": r.get("expression"),
                        "units": r.get("units"),
                        "review_state": r.get("review_state", "pending_review"),
                    }
                )
                if len(staged) >= 5:
                    break
    return {
        "status": live.get("status", "insufficient"),
        "workspace": workspace,
        "formulas": live.get("formulas", live.get("results", [])),
        "staff_pending_catalog": staged if user.is_staff else [],
    }


def _t_get_misconceptions(user, workspace: str, **kwargs) -> dict[str, Any]:
    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    q = str(kwargs.get("query", "")).strip()[:200].casefold()
    # Staged misconceptions remain pending_review: expose ONLY to authorized staff!
    if not user.is_staff:
        return {
            "status": "pending_review_only",
            "workspace": workspace,
            "misconceptions": [],
            "note": "Structured misconception catalog awaits independent academic review.",
        }
    recs = _pack_records("misconceptions-phase5e3-rich.json") or _pack_records(
        "misconceptions-phase5e3.json"
    )
    hits = []
    for r in recs:
        if (cid and r.get("concept_id") == cid) or (
            q
            and any(
                t in r.get("statement", "").casefold() for t in q.split() if len(t) >= 4
            )
        ):
            hits.append(r)
            if len(hits) >= 5:
                break
    return {
        "status": "ok" if hits else "insufficient",
        "workspace": workspace,
        "misconceptions": hits,
    }


def _t_get_mistakes(user, workspace: str, **kwargs) -> dict[str, Any]:
    limit = max(1, min(10, int(kwargs.get("limit", 8))))
    return academic_tools.get_student_mistakes(user, workspace, limit=limit)


def _t_get_diagnostics(user, workspace: str, **kwargs) -> dict[str, Any]:
    sessions = list(
        user.diagnostics.filter(workspace=workspace).order_by("-started")[:3]
    )
    return {
        "status": "ok",
        "workspace": workspace,
        "policy_ready": bool(diagnostics.policy()["ready"]),
        "recent_sessions": [
            {
                "id": s.pk,
                "stage": s.stage,
                "ended": s.ended.isoformat() if s.ended else None,
                "active": s.ended is None,
            }
            for s in sessions
        ],
    }


def _t_get_mastery(user, workspace: str, **kwargs) -> dict[str, Any]:
    return academic_tools.get_student_mastery(user, workspace)


def _t_get_retention(user, workspace: str, **kwargs) -> dict[str, Any]:
    profile = mastery.profile(user, workspace)
    concepts = profile.get("concepts", []) if isinstance(profile, dict) else []
    overdue = [
        c for c in concepts if c.get("due") or c.get("status") in ("Due", "Overdue")
    ]
    return {
        "status": "ok",
        "workspace": workspace,
        "total_concepts_tracked": len(concepts),
        "overdue_or_due_count": len(overdue),
        "sample": overdue[:6],
    }


def _t_get_revision_queue(user, workspace: str, **kwargs) -> dict[str, Any]:
    return academic_tools.get_revision_schedule(user, workspace)


def _t_get_active_plan(user, workspace: str, **kwargs) -> dict[str, Any]:
    plans = list(
        StudyPlan.objects.filter(user=user, workspace=workspace).order_by("-created")[
            :2
        ]
    )
    return {
        "status": "ok" if plans else "none",
        "workspace": workspace,
        "plans": [
            {
                "id": p.pk,
                "accepted": bool(getattr(p, "accepted", False)),
                "created": p.created.isoformat() if p.created else None,
            }
            for p in plans
        ],
    }


def _t_get_capacity(user, workspace: str, **kwargs) -> dict[str, Any]:
    prof = getattr(user, "profile", None)
    return {
        "status": "ok",
        "workspace": workspace,
        "daily_minutes": getattr(prof, "daily_minutes", None) if prof else None,
        "exam_date": str(getattr(prof, "exam_date", "")) if prof else "",
    }


def _t_get_coaching(user, workspace: str, **kwargs) -> dict[str, Any]:
    items = list(
        CoachingActivity.objects.filter(
            enrollment__user=user, enrollment__workspace=workspace, cancelled=False
        ).order_by("-start")[:8]
    )
    pending = [i for i in items if i.progress != "Completed" and not i.caught_up]
    return {
        "status": "ok" if items else "none",
        "workspace": workspace,
        "total_recent": len(items),
        "pending_count": len(pending),
        "items": [
            {
                "id": i.pk,
                "title": i.title[:80],
                "kind": i.kind[:30],
                "progress": i.progress,
                "minutes": i.minutes,
            }
            for i in items
        ],
    }


def _t_get_mock_performance(user, workspace: str, **kwargs) -> dict[str, Any]:
    return academic_tools.analyse_mock_test(user, workspace)


def _t_get_exam_metadata(user, workspace: str, **kwargs) -> dict[str, Any]:
    from study.preview import can_use_preview

    recs = _pack_records("historical-exams-verified-metadata.json")
    from .data_paths import resolve_data_file

    hist_path = resolve_data_file(
        "historical_summary.json",
        ".audit/historical-papers/analysis/historical_summary.json",
    )
    if (user.is_staff or can_use_preview(user)) and hist_path.is_file():
        try:
            hs = json.loads(hist_path.read_text(encoding="utf-8"))
            return {
                "status": "ok",
                "data_origin": "owner_supplied_private_analysis_unverified_rights",
                "sessions_count": len(recs),
                "owner_supplied_pdfs": hs.get("files_discovered", 0),
                "distinct_sessions_analyzed": hs.get("distinct_exam_sessions", 0),
                "sample_size": hs.get("sample_size", {}),
                "format_pct": hs.get("format_pct", {}),
                "mapping_status": hs.get("mapping_status", {}),
                "top_chapters": hs.get("top_chapters", [])[:12],
                "difficulty_benchmark": hs.get("difficulty_benchmark_summary", {}),
                "rights_verified": False,
                "official_nta_keys": 0,
                "note": hs.get("disclaimer", ""),
            }
        except (OSError, ValueError):
            pass
    return {
        "status": "ok" if recs else "no_data",
        "data_origin": "verified_metadata_only",
        "sessions_count": len(recs),
        "acquired_papers": 0,
        "acquired_answer_keys": 0,
        "note": "Verified session metadata only; zero authorized PYQs/keys ingested.",
    }


def _t_get_historical_learning_profile(user, workspace: str, **kwargs) -> dict[str, Any]:
    from study.preview import can_use_preview

    from .historical_learning import get_concept_historical_profile

    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    if not cid:
        return {"status": "clarification_needed", "note": "Specify a concept_id."}
    authorized = bool(user.is_staff or can_use_preview(user))
    return {"status": "ok", **get_concept_historical_profile(cid, authorized=authorized)}


def _t_recommend_historical_study_action(user, workspace: str, **kwargs) -> dict[str, Any]:
    from study.preview import can_use_preview

    from .historical_learning import recommend_learning_action

    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    if not cid:
        return {"status": "clarification_needed", "note": "Specify a concept_id."}
    authorized = bool(user.is_staff or can_use_preview(user))
    raw_conf = kwargs.get("confidence_pct")
    conf = int(raw_conf) if isinstance(raw_conf, (int, float)) else None
    return {
        "status": "ok",
        **recommend_learning_action(
            user,
            cid,
            workspace,
            confidence_pct=conf,
            authorized_historical=authorized,
        ),
    }


def _t_get_student_journey_context(user, workspace: str, **kwargs) -> dict[str, Any]:
    from study.journey_v2 import get_student_journey_context

    return {"status": "ok", **get_student_journey_context(user, workspace)}


def _t_get_chapter_frequency_reference(user, workspace: str, **kwargs) -> dict[str, Any]:
    from .historical_learning import get_chapter_frequency_reference

    subj = str(kwargs.get("subject", "")).strip() or None
    ch = str(kwargs.get("chapter_code", "")).strip()[:20] or None
    out = get_chapter_frequency_reference(
        subject=subj, chapter_code=ch, include_cross_validation=bool(ch)
    )
    # Keep tool output compact when querying broadly
    if not ch and len(out.get("records", [])) > 15:
        out = dict(out)
        out["records"] = sorted(
            out["records"], key=lambda r: -r["reported_count"]
        )[:15]
        out["truncated_to_top"] = 15
    return out


def _t_search_pyqs(user, workspace: str, **kwargs) -> dict[str, Any]:
    q = str(kwargs.get("query", "")).strip()[:200]
    return academic_tools.search_pyqs(user, workspace, q)


def _t_get_mentor_prefs(user, workspace: str, **kwargs) -> dict[str, Any]:
    pref = mentor_memory.get_preferences(user)
    return {
        "status": "ok",
        "language": pref.language,
        "difficulty": pref.difficulty,
        "hint_style": pref.hint_style,
        "note": "Communication preferences only; NOT verified academic mastery.",
    }


def _t_recommend_practice(user, workspace: str, **kwargs) -> dict[str, Any]:
    cid = str(kwargs.get("concept_id", "")).strip()[:40]
    if not cid:
        return {
            "status": "clarification_needed",
            "workspace": workspace,
            "questions": [],
        }
    return academic_tools.select_questions(
        user, workspace, cid, purpose="Guided", limit=3
    )


def _t_predict_next_question_type(user, workspace: str, **kwargs) -> dict[str, Any]:
    cid = str(kwargs.get("concept_id", "")).strip()[:40] or None
    return question_predictor.recommend_next_question_type(
        user, workspace, concept_id=cid
    )


def _t_propose_study_plan(user, workspace: str, **kwargs) -> dict[str, Any]:
    return academic_tools.propose_study_plan(user, workspace)


# Explicit, immutable allowlist of internal tools (zero dynamic getattr / eval!).
TOOL_REGISTRY: dict[str, ToolSpec] = {
    spec.name: spec
    for spec in (
        ToolSpec(
            "search_knowledge",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Hybrid RAG search over authorized docs",
            False,
            frozenset({"query", "limit", "concept_id", "subject"}),
            6,
            _t_search_knowledge,
        ),
        ToolSpec(
            "get_concept",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Canonical concept metadata",
            False,
            frozenset({"concept_id"}),
            1,
            _t_get_concept,
        ),
        ToolSpec(
            "get_prerequisites",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Knowledge-graph prerequisite edges",
            False,
            frozenset({"concept_id"}),
            10,
            _t_get_prerequisites,
        ),
        ToolSpec(
            "get_formulas",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Formula lookup (authorized + staff pending)",
            False,
            frozenset({"query", "concept_id"}),
            5,
            _t_get_formulas,
        ),
        ToolSpec(
            "get_misconceptions",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Structured misconception lookup (staff pending)",
            False,
            frozenset({"query", "concept_id"}),
            5,
            _t_get_misconceptions,
        ),
        ToolSpec(
            "get_mistakes",
            "read_only",
            DataClass.PRIVATE,
            "Owner-scoped mistake notebook",
            False,
            frozenset({"limit"}),
            10,
            _t_get_mistakes,
        ),
        ToolSpec(
            "get_diagnostics",
            "read_only",
            DataClass.PRIVATE,
            "Owner-scoped diagnostic session status",
            False,
            frozenset(),
            3,
            _t_get_diagnostics,
        ),
        ToolSpec(
            "get_mastery",
            "read_only",
            DataClass.PRIVATE,
            "Authoritative mastery profile",
            False,
            frozenset(),
            20,
            _t_get_mastery,
        ),
        ToolSpec(
            "get_retention",
            "read_only",
            DataClass.PRIVATE,
            "Retention/due concept evidence",
            False,
            frozenset(),
            10,
            _t_get_retention,
        ),
        ToolSpec(
            "get_revision_queue",
            "read_only",
            DataClass.PRIVATE,
            "Authoritative revision queue",
            False,
            frozenset(),
            10,
            _t_get_revision_queue,
        ),
        ToolSpec(
            "get_active_plan",
            "read_only",
            DataClass.PRIVATE,
            "Active study plan metadata",
            False,
            frozenset(),
            2,
            _t_get_active_plan,
        ),
        ToolSpec(
            "get_capacity",
            "read_only",
            DataClass.PRIVATE,
            "Configured daily study capacity",
            False,
            frozenset(),
            1,
            _t_get_capacity,
        ),
        ToolSpec(
            "get_coaching",
            "read_only",
            DataClass.PRIVATE,
            "Owner-scoped coaching backlog",
            False,
            frozenset(),
            8,
            _t_get_coaching,
        ),
        ToolSpec(
            "get_mock_performance",
            "read_only",
            DataClass.PRIVATE,
            "Owner-scoped external mock analysis",
            False,
            frozenset(),
            10,
            _t_get_mock_performance,
        ),
        ToolSpec(
            "get_exam_metadata",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Verified NEET/AIPMT metadata (no PYQs)",
            False,
            frozenset(),
            33,
            _t_get_exam_metadata,
        ),
        ToolSpec(
            "search_pyqs",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Authorized PYQ search (honest no_data)",
            False,
            frozenset({"query"}),
            5,
            _t_search_pyqs,
        ),
        ToolSpec(
            "get_historical_learning_profile",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Structured factual Historical Evidence Profile for a canonical concept (no future probability claims)",
            False,
            frozenset({"concept_id"}),
            1,
            _t_get_historical_learning_profile,
        ),
        ToolSpec(
            "recommend_historical_study_action",
            "recommendation",
            DataClass.PRIVATE,
            "Stage-aware study sequence blending authoritative student evidence with historical structure sample",
            False,
            frozenset({"concept_id", "confidence_pct"}),
            1,
            _t_recommend_historical_study_action,
        ),
        ToolSpec(
            "get_chapter_frequency_reference",
            "read_only",
            DataClass.PUBLIC_ACADEMIC,
            "Unverified external aggregate chapter frequency reference (2010-2026), distinct from extracted paper evidence",
            False,
            frozenset({"subject", "chapter_code"}),
            15,
            _t_get_chapter_frequency_reference,
        ),
        ToolSpec(
            "get_student_journey_context",
            "read_only",
            DataClass.PRIVATE,
            "Complete owner-scoped onboarding, previous attempts, confidence, baseline snapshot, target, capacity, and plan context",
            False,
            frozenset(),
            1,
            _t_get_student_journey_context,
        ),
        ToolSpec(
            "get_mentor_prefs",
            "read_only",
            DataClass.PRIVATE,
            "Student communication preferences",
            False,
            frozenset(),
            1,
            _t_get_mentor_prefs,
        ),
        ToolSpec(
            "recommend_practice",
            "recommendation",
            DataClass.PRIVATE,
            "Suggest eligible Guided questions",
            False,
            frozenset({"concept_id"}),
            3,
            _t_recommend_practice,
        ),
        ToolSpec(
            "predict_next_question_type",
            "recommendation",
            DataClass.PRIVATE,
            "Response-driven next question-type recommendation (zero fake PYQ weightage)",
            False,
            frozenset({"concept_id"}),
            1,
            _t_predict_next_question_type,
        ),
        ToolSpec(
            "propose_study_plan",
            "proposal",
            DataClass.PRIVATE,
            "Read-only proposal from planner engine",
            False,
            frozenset(),
            1,
            _t_propose_study_plan,
        ),
    )
}


def execute_tool(
    user, workspace: str, name: str, args: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Validate and execute one allowlisted internal tool with strict isolation."""
    if name not in TOOL_REGISTRY:
        raise Failure("invalid")
    spec = TOOL_REGISTRY[name]
    validate_owner(user, workspace, "search")
    if spec.requires_staff and not user.is_staff:
        raise Failure("denied")
    clean_args = args or {}
    if not isinstance(clean_args, dict) or not set(clean_args).issubset(
        spec.allowed_args
    ):
        raise Failure("invalid")
    t0 = time.perf_counter()
    try:
        payload = spec.handler(user, workspace, **clean_args)
    except Failure:
        raise
    except Exception:
        # Fail closed without leaking internal stack traces or DB internals
        return {
            "tool": name,
            "category": spec.category,
            "data_class": spec.data_class.value,
            "status": "unavailable",
            "data": {},
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
        }
    encoded = json.dumps(payload, ensure_ascii=False, default=str)
    truncated = len(encoded.encode("utf-8")) > MAX_RESULT_BYTES
    if truncated:
        payload = {
            "status": payload.get("status", "ok"),
            "truncated": True,
            "note": "Output capped to preserve context budget.",
        }
    return {
        "tool": name,
        "category": spec.category,
        "data_class": spec.data_class.value,
        "status": payload.get("status", "ok"),
        "truncated": truncated,
        "data": payload,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
    }


def _safe_unused_imports_guard():
    return (Attempt, Concept, Dependency, Mistake, revision, enabled)
