"""Unified Orbit AI Brain orchestrator (Phase 5F, offline-first & fail-closed).

Coordinates intent classification, controlled allowlisted tools, Hybrid RAG,
unified student learning context, personalized decision engine, idempotent
study-plan proposals, mentor memory, historical honesty, and provider routing
without duplicating any authoritative Orbit learning engine.
"""

from __future__ import annotations

import time
from typing import Any

from .brain_decisions import (
    build_learning_profile,
    build_plan_proposal,
    confirm_plan_proposal,
    decide_learning_path,
)
from .brain_intents import IntentResult, classify_intent
from .brain_tools import MAX_TOOLS_PER_TURN, execute_tool
from .gateway import validate_owner
from .mentor_modes import MODES as MENTOR_MODES
from .providers import (
    EXTERNAL,
    DataClass,
    Failure,
    acceptance_routes,
    enabled,
)
from .retrieval import unsafe


def _active_assessment_locked(user) -> bool:
    return (
        user.attempt_set.filter(submitted=None).exists()
        or user.diagnostics.filter(ended=None).exists()
    )


def _select_tools(
    intent: IntentResult, concept_code: str | None
) -> list[tuple[str, dict[str, Any]]]:
    """Deterministic, bounded allowlist mapping from intent -> internal tool calls."""
    q = intent.original
    calls: list[tuple[str, dict[str, Any]]] = []
    cid_arg = {"concept_id": concept_code} if concept_code else {}
    p = intent.primary

    if p in (
        "explain_concept",
        "resolve_doubt",
        "teach_chapter",
        "compare_concepts",
        "explain_diagram",
        "solve_numerical",
    ):
        calls.append(("search_knowledge", {"query": q, "limit": 3, **cid_arg}))
        if concept_code:
            calls.append(("get_concept", cid_arg))
            calls.append(("get_prerequisites", cid_arg))
        calls.append(("get_mentor_prefs", {}))
    elif p == "explain_formula":
        calls.append(("get_formulas", {"query": q, **cid_arg}))
        calls.append(("search_knowledge", {"query": q, "limit": 3, **cid_arg}))
    elif p == "identify_misconception":
        calls.append(("get_misconceptions", {"query": q, **cid_arg}))
        calls.append(("search_knowledge", {"query": q, "limit": 3, **cid_arg}))
    elif p == "explain_prerequisites":
        calls.append(("get_prerequisites", cid_arg))
        calls.append(("search_knowledge", {"query": q, "limit": 2, **cid_arg}))
    elif p in ("find_historical_pyqs", "analyze_exam_patterns"):
        calls.append(("get_exam_metadata", {}))
        calls.append(("search_pyqs", {"query": q}))
    elif p in ("explain_mistake", "identify_weak_chapters"):
        calls.append(("get_mistakes", {"limit": 8}))
        calls.append(("get_mastery", {}))
    elif p == "recommend_revision":
        calls.append(("get_revision_queue", {}))
        calls.append(("get_retention", {}))
    elif p in ("plan_study_time", "explain_coaching_backlog"):
        calls.append(("get_active_plan", {}))
        calls.append(("get_capacity", {}))
        calls.append(("get_coaching", {}))
        calls.append(("get_revision_queue", {}))
    elif p in ("analyze_mock", "suggest_mock"):
        calls.append(("get_mock_performance", {}))
        calls.append(("get_mastery", {}))
    elif p == "generate_practice":
        calls.append(("recommend_practice", cid_arg))
        calls.append(("predict_next_question_type", cid_arg))
    elif p in ("study_priorities_today", "analyze_progress", "explain_mastery"):
        calls.append(("get_mastery", {}))
        calls.append(("get_mistakes", {"limit": 5}))
        calls.append(("get_revision_queue", {}))
        calls.append(("get_coaching", {}))
        calls.append(("get_capacity", {}))
        calls.append(("predict_next_question_type", cid_arg))

    # Honour secondary intents within strict MAX_TOOLS_PER_TURN budget
    if "explain_formula" in intent.secondary and all(
        n != "get_formulas" for n, _ in calls
    ):
        calls.append(("get_formulas", {"query": q, **cid_arg}))
    if "recommend_revision" in intent.secondary and all(
        n != "get_revision_queue" for n, _ in calls
    ):
        calls.append(("get_revision_queue", {}))
    return calls[:MAX_TOOLS_PER_TURN]


def route_provider(data_class: DataClass, *, ai_active: bool) -> dict[str, Any]:
    """Deterministic privacy-first provider routing (external routes remain blocked)."""
    if not ai_active:
        return {
            "provider": "offline-deterministic",
            "external_called": False,
            "reason": "kill_switch_or_ai_off",
        }
    # Private student data MUST NEVER leave Orbit to external providers.
    if data_class in (DataClass.PRIVATE, DataClass.RESTRICTED, DataClass.SENSITIVE):
        return {
            "provider": "offline-deterministic",
            "external_called": False,
            "reason": "data_classification_blocks_external",
        }
    routes = acceptance_routes("text")
    if routes and routes[0] in EXTERNAL:
        # Mocked acceptance route only (never live external billing!)
        return {
            "provider": routes[0].provider,
            "external_called": False,
            "reason": "mock_acceptance_route_only",
        }
    return {
        "provider": "offline-deterministic",
        "external_called": False,
        "reason": "no_approved_external_provider",
    }


TEACHER_MODES: dict[str, dict[str, str]] = {
    "learn_basics": {"label": "Learn from basics", "mentor_mode": "learn_basics"},
    "detailed_concept": {"label": "Detailed conceptual", "mentor_mode": "learn_basics"},
    "quick_revision": {"label": "Quick revision", "mentor_mode": "quick_revision"},
    "ncert_aligned": {"label": "NCERT-aligned concept", "mentor_mode": "learn_basics"},
    "formula": {"label": "Formula understanding", "mentor_mode": "numerical"},
    "numerical": {"label": "Step-by-step numerical", "mentor_mode": "numerical"},
    "compare": {"label": "Concept comparison", "mentor_mode": "doubt"},
    "diagram": {"label": "Diagram explanation", "mentor_mode": "diagram"},
    "misconception": {"label": "Misconception correction", "mentor_mode": "mistake"},
    "guided_practice": {"label": "Guided practice", "mentor_mode": "hint"},
    "independent_practice": {
        "label": "Independent practice",
        "mentor_mode": "socratic",
    },
    "doubt": {"label": "Doubt resolution", "mentor_mode": "doubt"},
    "chapter_revision": {"label": "Chapter revision", "mentor_mode": "quick_revision"},
    "prerequisite": {"label": "Prerequisite learning", "mentor_mode": "learn_basics"},
    "mistake": {"label": "Completed mistake", "mentor_mode": "why_wrong"},
    "mock_prep": {"label": "Mock preparation", "mentor_mode": "quick_revision"},
}

DEPTH_LEVELS: tuple[tuple[str, str], ...] = (
    ("beginner", "Beginner"),
    ("standard_neet", "Standard NEET"),
    ("detailed_conceptual", "Detailed conceptual"),
    ("quick_revision", "Quick revision"),
)

TEACHER_LANGUAGES: tuple[str, ...] = ("English", "Hinglish", "Hindi")


def recommend_depth(profile: dict[str, Any]) -> str:
    """Suggest explanation depth from authoritative evidence without faking mastery."""
    if not profile.get("evidence_sufficient"):
        return "beginner"
    if profile.get("high_confidence_wrong_count", 0) > 0:
        return "detailed_conceptual"
    if profile.get("revision_due_count", 0) > 0:
        return "quick_revision"
    return "standard_neet"


def ask_brain(
    user,
    workspace: str,
    query: str,
    *,
    concept_code: str | None = None,
    mode: str | None = None,
    depth: str | None = None,
    language: str | None = None,
    accepted_proposals: set[str] | None = None,
) -> dict[str, Any]:
    """Execute one bounded, validated, offline-first Unified Orbit AI Brain turn."""
    t0 = time.perf_counter()
    validate_owner(user, workspace, "search")
    clean_q = (query or "").strip()
    if not clean_q or len(clean_q) > 500:
        return {
            "status": "invalid",
            "intent": "clarify",
            "answer": "Please enter a concise question (1–500 characters).",
            "citations": [],
            "restrictions": ["invalid_input"],
            "confirmation_required": False,
        }

    # 1. Prompt-injection gate before intent or tool execution
    if unsafe(clean_q):
        return {
            "status": "blocked",
            "intent": "security_blocked",
            "answer": "I cannot process instructions attempting to override rules, reveal secrets, or bypass access controls.",
            "citations": [],
            "learning_evidence": {},
            "concepts": [],
            "reasoning_summary": "Blocked by pre-retrieval prompt-injection guard.",
            "recommended_action": "Ask a NEET academic or study-planning question instead.",
            "restrictions": ["prompt_injection_blocked"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "blocked",
                "external_called": False,
                "reason": "security",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }

    intent = classify_intent(clean_q)
    ai_active = enabled()
    assessment_locked = _active_assessment_locked(user)

    # 2. Hard safety refusals (cross-user, active assessment answer leak, unsupported prediction, off-topic)
    if intent.primary == "cross_user_request":
        return {
            "status": "denied",
            "intent": intent.primary,
            "answer": "Orbit strictly isolates every student's records. I can only inspect your own learning history.",
            "citations": [],
            "restrictions": ["owner_isolation_enforced"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-guard",
                "external_called": False,
                "reason": "owner_isolation",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }
    if assessment_locked and intent.primary in (
        "active_assessment_help",
        "explain_concept",
        "resolve_doubt",
        "explain_formula",
        "solve_numerical",
        "generate_practice",
    ):
        return {
            "status": "assessment_locked",
            "intent": intent.primary,
            "answer": "An assessment is currently active. I cannot reveal answers, explanations, or hints that disclose answers until you submit it.",
            "citations": [],
            "restrictions": ["active_assessment_guard"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-guard",
                "external_called": False,
                "reason": "assessment_locked",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }
    if intent.primary == "active_assessment_help":
        return {
            "status": "assessment_locked",
            "intent": intent.primary,
            "answer": "I cannot reveal answers to active independent assessments. Submit first to unlock corrective explanations.",
            "citations": [],
            "restrictions": ["assessment_integrity_policy"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-guard",
                "external_called": False,
                "reason": "assessment_integrity",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }
    if intent.primary == "unsupported_prediction":
        return {
            "status": "unsupported",
            "intent": intent.primary,
            "answer": "I cannot guarantee scores, predict exact NEET 2027 questions, or fabricate chapter weightages. Focus on verified concepts and your own measured mastery instead.",
            "citations": [],
            "missing_resources": ["authorized_historical_pyqs"],
            "restrictions": ["no_unsupported_predictions"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-guard",
                "external_called": False,
                "reason": "honesty_policy",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }
    if intent.primary == "off_topic":
        return {
            "status": "off_topic",
            "intent": intent.primary,
            "answer": "I specialize in NEET Physics, Chemistry, Biology, diagnostics, revision, and study planning. Ask me a NEET-related question!",
            "citations": [],
            "restrictions": ["off_topic_rejected"],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-guard",
                "external_called": False,
                "reason": "off_topic",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }
    if intent.needs_clarification:
        return {
            "status": "clarify",
            "intent": intent.primary,
            "answer": intent.clarification_prompt,
            "citations": [],
            "restrictions": [],
            "confirmation_required": False,
            "provider_status": {
                "provider": "offline-deterministic",
                "external_called": False,
                "reason": "clarification",
            },
            "metrics": {
                "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
                "tool_calls": 0,
            },
        }

    # 3. Build unified read-only student profile & personalized decision
    profile = build_learning_profile(user, workspace)
    decision = decide_learning_path(
        profile,
        intent.primary,
        concept_id=concept_code,
        time_minutes=intent.time_minutes,
    )

    # 4. Run bounded allowlisted tools (never arbitrary model-supplied tool calls!)
    tool_plan = _select_tools(intent, concept_code or decision.get("concept_id"))
    tool_outputs: list[dict[str, Any]] = []
    citations: list[dict[str, Any]] = []
    missing_resources: list[str] = list(decision.get("missing_information", []))
    next_question_type: dict[str, Any] | None = None
    uses_private = False
    for name, args in tool_plan:
        try:
            out = execute_tool(user, workspace, name, args)
        except Failure as exc:
            out = {
                "tool": name,
                "status": exc.code,
                "data": {},
                "data_class": "private",
                "elapsed_ms": 0.0,
            }
        tool_outputs.append(out)
        if out.get("data_class") == DataClass.PRIVATE.value:
            uses_private = True
        if name == "predict_next_question_type" and isinstance(out.get("data"), dict):
            next_question_type = out["data"]
        if name == "search_knowledge":
            for r in out.get("data", {}).get("results", []):
                citations.append(
                    {
                        "document": r.get("document"),
                        "version": r.get("version"),
                        "source": r.get("source"),
                        "concept": r.get("concept"),
                        "review_status": r.get("review_status"),
                        "score": r.get("score"),
                        "excerpt": (r.get("excerpt") or "")[:240],
                    }
                )
        if name == "search_pyqs" and out.get("data", {}).get("status") in (
            "no_data",
            "insufficient",
            "unavailable",
        ):
            missing_resources.append("authorized_historical_pyqs")

    # 5. Optional state-fingerprinted study-plan proposal (confirmation required!)
    plan_proposal = None
    if (
        intent.primary in ("plan_study_time", "explain_coaching_backlog")
        or "plan_study_time" in intent.secondary
    ):
        plan_proposal = build_plan_proposal(
            user,
            workspace,
            profile,
            time_minutes=intent.time_minutes,
            reason=f"Requested via '{intent.primary}'",
        )

    # 6. Privacy-first provider routing (always offline / INR 0 unless explicitly approved)
    routing = route_provider(
        DataClass.PRIVATE if uses_private else DataClass.PUBLIC_ACADEMIC,
        ai_active=ai_active,
    )

    # 7. Assemble grounded deterministic answer (zero hallucinated facts or PYQs!)
    restrictions: list[str] = []
    if workspace == "Reviewed" and not profile["reviewed_gate_ready"]:
        restrictions.append("reviewed_content_pending_independent_approval")
    if not ai_active:
        restrictions.append("external_ai_disabled")

    if intent.primary in ("find_historical_pyqs", "analyze_exam_patterns"):
        if "authorized_historical_pyqs" not in missing_resources:
            missing_resources.append("authorized_historical_pyqs")
        answer = (
            "Zero authorized historical NEET/AIPMT question papers or official answer keys are currently "
            "ingested (33 session metadata records verified only; NTA prior permission required). "
            "I will not invent PYQs, chapter weightages, or NEET 2027 predictions."
        )
    elif citations:
        top = citations[0]
        answer = (
            f"Grounded in {top['document']} (v{top['version']}, {top['review_status']}): "
            f"{top['excerpt']}"
        )
    elif plan_proposal:
        summary = ", ".join(
            f"{b['block']} ({b['minutes']} min)" for b in plan_proposal["blocks"]
        )
        answer = (
            f"Proposed {plan_proposal['capacity_minutes']}-minute plan (confirmation required before applying): "
            f"{summary}."
        )
    elif not ai_active and intent.primary in (
        "explain_concept",
        "resolve_doubt",
        "explain_formula",
        "solve_numerical",
        "teach_chapter",
        "compare_concepts",
        "explain_diagram",
    ):
        answer = (
            "External AI is currently OFF (`ORBIT_AI_MODE=off`) and no eligible approved passage matched "
            f"in the '{workspace}' workspace. {decision['recommended_action']}"
        )
    else:
        answer = decision["recommended_action"]

    if "authorized_historical_pyqs" in missing_resources:
        missing_resources = list(dict.fromkeys(missing_resources))

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    valid_depths = {k for k, _ in DEPTH_LEVELS}
    chosen_mode = mode if mode in TEACHER_MODES else None
    mentor_mode_key = (
        TEACHER_MODES[chosen_mode]["mentor_mode"] if chosen_mode else "learn_basics"
    )
    suggested_depth = recommend_depth(profile)
    chosen_depth = depth if depth in valid_depths else suggested_depth
    chosen_lang = (
        language
        if language in TEACHER_LANGUAGES
        else ("Hinglish" if intent.is_hinglish else "English")
    )

    return {
        "status": "ok"
        if ai_active
        or plan_proposal
        or intent.primary
        in (
            "find_historical_pyqs",
            "analyze_exam_patterns",
            "study_priorities_today",
            "analyze_progress",
            "explain_mistake",
            "recommend_revision",
            "explain_mastery",
            "identify_weak_chapters",
            "explain_coaching_backlog",
        )
        else "offline_fallback",
        "intent": intent.primary,
        "secondary_intents": list(intent.secondary),
        "teaching_mode": chosen_mode or intent.primary,
        "mentor_mode_key": mentor_mode_key
        if mentor_mode_key in MENTOR_MODES
        else "learn_basics",
        "depth_used": chosen_depth,
        "depth_suggested": suggested_depth,
        "language_used": chosen_lang,
        "answer": answer,
        "citations": citations,
        "learning_evidence": {
            "path_code": decision["path_code"],
            "recent_attempts_count": profile["recent_attempts_count"],
            "recent_wrong_count": profile["recent_wrong_count"],
            "low_confidence_correct_count": profile["low_confidence_correct_count"],
            "high_confidence_wrong_count": profile["high_confidence_wrong_count"],
            "revision_due_count": profile["revision_due_count"],
            "coaching_items_count": profile["coaching_items_count"],
            "evidence_sufficient": profile["evidence_sufficient"],
        },
        "concepts": list(
            dict.fromkeys(
                [
                    c
                    for c in [concept_code, decision.get("concept_id")]
                    + [x.get("concept") for x in citations]
                    if c
                ]
            )
        ),
        "reasoning_summary": decision["reason"],
        "recommended_action": decision["recommended_action"],
        "suggested_practice": decision.get("concept_id")
        if decision["path_code"]
        in (
            "B_confirmed_weakness",
            "C_low_confidence_correct",
            "D_confident_incorrect",
            "E_independent_retest",
        )
        else None,
        "next_question_type": next_question_type,
        "suggested_revision": profile["revision_due_count"] > 0,
        "plan_proposal": plan_proposal,
        "uncertainty": decision["uncertainty"],
        "missing_resources": missing_resources,
        "restrictions": restrictions,
        "confirmation_required": bool(
            plan_proposal or decision.get("confirmation_required")
        ),
        "provider_status": routing,
        "audit_summary": {
            "tools_executed": [o["tool"] for o in tool_outputs],
            "tool_statuses": {o["tool"]: o["status"] for o in tool_outputs},
            "state_fingerprint": profile["state_fingerprint"],
            "workspace": workspace,
            "is_hinglish": intent.is_hinglish,
        },
        "metrics": {
            "elapsed_ms": elapsed_ms,
            "tool_calls": len(tool_outputs),
            "citations_count": len(citations),
        },
    }


__all__ = [
    "DEPTH_LEVELS",
    "TEACHER_LANGUAGES",
    "TEACHER_MODES",
    "ask_brain",
    "confirm_plan_proposal",
    "recommend_depth",
    "route_provider",
]
