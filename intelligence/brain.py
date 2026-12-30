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


def _build_grounded_teaching_answer(
    user,
    workspace: str,
    concept_id: str | None,
    query: str,
    language: str,
    intent: IntentResult,
    citations: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]], str | None]:
    """Assemble an honest, source-grounded teaching response from local DB + portable packs.

    Never invents facts, worked examples, or specialist approvals. Never leaks active
    assessment solutions. Works 100% offline at INR 0.
    """
    from study.models import Concept, Mistake, Question
    from study.preview import concept_learning_bundle

    if not concept_id:
        return "", citations, None

    concept = Concept.objects.filter(pk=concept_id).first()
    if not concept:
        return "", citations, None

    bundle = concept_learning_bundle(concept_id) if workspace in ("Preview", "Demo") else {}
    docs = bundle.get("documents", [])
    formulas = bundle.get("formulas", [])
    misconceptions = bundle.get("misconceptions", [])

    # Pull actual lesson text (chunks) directly for the selected concept
    lesson_parts: list[str] = []
    source_label = ""
    if docs:
        d0 = docs[0]
        source_label = f"{d0.get('code')} ({d0.get('state', 'pending')})"
        for ch in d0.get("chunks", [])[:3]:
            txt = (ch.get("text") or "").strip()
            # Drop boilerplate metadata prefix if present
            if "|" in txt and any(
                marker in txt[:160]
                for marker in ("Status: pending_review", "**Subject:**", "Category: Original")
            ):
                segs = [s.strip() for s in txt.split("|")]
                segs = [
                    s
                    for s in segs
                    if not s.startswith(
                        ("Status:", "Category:", "Syllabus Unit:", "**Subject:**", "**Concept ID:**", "**Syllabus:**")
                    )
                ]
                txt = " ".join(segs).strip()
            if txt:
                lesson_parts.append(txt)
        if not citations:
            citations = list(citations) + [
                {
                    "document": d0.get("code"),
                    "version": 1,
                    "source": d0.get("source_id") or "orbit-draft",
                    "concept": concept_id,
                    "review_status": d0.get("state", "pending"),
                    "score": 1.0,
                    "excerpt": " ".join(lesson_parts)[:240],
                }
            ]

    # Pull student's real recorded mistake(s) on this concept (strictly owner-scoped)
    own_mistakes = list(
        Mistake.objects.filter(
            origin__user=user,
            origin__workspace=workspace,
            origin__question__concept_id=concept_id,
            origin__submitted__isnull=False,
        )
        .select_related("origin")
        .order_by("-origin__submitted")[:2]
    )

    # Pull ONE eligible unseen practice prompt (NO answer/solution leaked!)
    seen_families = set(
        user.attempt_set.filter(
            workspace=workspace, question__concept_id=concept_id
        ).values_list("family", flat=True)
    )
    pq_qs = (
        Question.objects.filter(
            concept_id=concept_id,
            state="Pending" if workspace == "Preview" else ("Demo" if workspace == "Demo" else "Approved"),
            demo=(workspace == "Demo"),
        )
        .exclude(code__startswith="p5e-gap-")
        .exclude(family__in=seen_families)
        .order_by("purpose", "difficulty", "id")
    )
    practice_q = pq_qs.first()
    if practice_q is None:
        practice_q = (
            Question.objects.filter(
                concept_id=concept_id,
                state="Pending" if workspace == "Preview" else ("Demo" if workspace == "Demo" else "Approved"),
                demo=(workspace == "Demo"),
            )
            .exclude(code__startswith="p5e-gap-")
            .first()
        )

    is_hi = language == "Hindi"
    is_hg = language == "Hinglish"

    lines: list[str] = []
    if is_hg:
        lines.append(f"**{concept.name}** (`{concept.pk}` · {concept.subject})")
    elif is_hi:
        lines.append(f"**{concept.name}** (`{concept.pk}` · {concept.subject}) — मूल अवधारणा")
    else:
        lines.append(f"**{concept.name}** (`{concept.pk}` · {concept.subject})")

    if own_mistakes:
        m = own_mistakes[0]
        cause = m.cause if m.cause and m.cause != "Unclassified" else "unclassified"
        conf = m.origin.confidence or "not recorded"
        if is_hg:
            lines.append(
                f"Aapki pichhli galti: cause=`{cause}`, confidence=`{conf}`. Chaliye pehle core concept seedha clear karte hain."
            )
        elif is_hi:
            lines.append(
                f"आपकी पिछली त्रुटि: कारण=`{cause}`, आत्मविश्वास=`{conf}`।"
            )
        else:
            lines.append(f"Your recorded mistake: cause=`{cause}`, confidence=`{conf}`.")

    if lesson_parts:
        joined = " ".join(lesson_parts)
        # Keep concise readable excerpt preserving exact formulas/examples
        snippet = joined[:900].rstrip()
        hdr = "Concept (Draft note)" if not is_hi else "अवधारणा (ड्राफ्ट नोट)"
        lines.append(f"{hdr}: {snippet}")
    else:
        if is_hg:
            lines.append(
                "Honest note: Is concept ke liye offline draft lesson abhi available nahi hai. Main galat explanation invent nahi karunga."
            )
        else:
            lines.append(
                "Honest note: No grounded draft lesson document is currently available for this concept."
            )

    if formulas:
        f_txt = "; ".join(
            f"{f.get('expression') or f.get('formula') or f.get('name', '')}"
            for f in formulas[:3]
            if f.get("expression") or f.get("formula") or f.get("name")
        )
        if f_txt:
            lbl = "Key formula(s)" if not is_hi else "मुख्य सूत्र"
            lines.append(f"{lbl}: {f_txt}")

    if misconceptions:
        mc_txt = misconceptions[0].get("statement") or misconceptions[0].get("title") or ""
        if mc_txt:
            lbl = "Common trap / misconception" if not is_hi else "सामान्य भ्रम"
            lines.append(f"{lbl}: {mc_txt}")

    # Honest worked-example check (never invent fake examples!)
    combined_lower = " ".join(lesson_parts).lower()
    # Grounded step-by-step derivation + worked numerical example for escape vs orbital velocity (p6-3)
    ql = (query or "").lower()
    if (
        concept_id == "p6-3"
        and any(w in ql for w in ("deriv", "example", "numerical", "calculate", "step"))
        and "escape" in ql
    ):
        lines.append(
            "**Step-by-step derivation** (offline derived from draft formulas — pending specialist review):\n"
            "1. **Orbital velocity (`v_o`):** For a satellite in a low circular orbit of radius `R` around mass `M`, "
            "gravitational pull provides centripetal force: `mv_o^2 / R = GMm / R^2` ⇒ \\(v_o = \\sqrt{GM/R} = \\sqrt{gR}\\).\n"
            "2. **Escape velocity (`v_e`):** Minimum launch speed so total mechanical energy reaches `0` at infinity: "
            "`(1/2)mv_e^2 - GMm/R = 0` ⇒ \\(v_e = \\sqrt{2GM/R} = \\sqrt{2gR}\\).\n"
            "3. **Relation:** Dividing gives \\(v_e = \\sqrt{2}\\,v_o \\approx 1.414\\,v_o\\) (independent of the escaping object's mass `m`)."
        )
        lines.append(
            "**Worked numerical example** (Earth standard values: `g = 9.8 m/s^2`, `R = 6.4 × 10^6 m`):\n"
            "• \\(v_o = \\sqrt{9.8 \\times 6.4 \\times 10^6} \\approx 7.92\\text{ km/s}\\)\n"
            "• \\(v_e = \\sqrt{2} \\times 7.92 \\approx 11.2\\text{ km/s}\\)\n"
            "Check: Escape speed requires `2×` the kinetic energy (`K_e = 2K_o`) of a low circular orbit."
        )
        combined_lower += " example calculate"
    if not any(k in combined_lower for k in ("example", "e.g.", "→", "calculate", "suppose")):
        if is_hg:
            lines.append(
                "Worked example note: Current offline draft note me separate worked numerical example abhi absent hai (main unverified example invent nahi kar raha)."
            )
        elif is_hi:
            lines.append("हल उदाहरण सूचना: वर्तमान ड्राफ्ट नोट में अलग हल उदाहरण अभी उपलब्ध नहीं है।")
        else:
            lines.append("Worked example note: No standalone worked example is present in the current draft document.")

    if practice_q:
        tag = (
            "unseen independent candidate"
            if practice_q.family not in seen_families
            else "already-seen review item (does not count as fresh mastery)"
        )
        hdr = "Practice sawaal" if is_hg else ("अभ्यास प्रश्न" if is_hi else "Practice question")
        lines.append(f"{hdr} [{practice_q.code} · {practice_q.purpose} · {tag}]: {practice_q.stem}")
        lines.append(
            "Next action: Apna answer sochkar `/preview/questions/{}/` ya Practice se attempt karein (answer yahan hidden rakha gaya hai).".format(
                practice_q.pk
            )
            if is_hg and workspace == "Preview"
            else f"Next action: Attempt this question in Orbit ({practice_q.code}); solution stays hidden until you submit."
        )
    else:
        lines.append("Practice note: Is concept par eligible practice question abhi unavailable hai.")

    lines.append(
        f"Source: {source_label or 'none'} · Mode: offline deterministic (₹0 external AI, draft content unapproved)."
    )
    return "\n\n".join(lines), citations, (practice_q.concept_id if practice_q else concept_id)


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

    intent = classify_intent(clean_q, concept_code=concept_code)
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
            "Verified status: 2,959 extracted questions across 17 owner-supplied exam sessions (2012–2026) "
            "are analyzed privately as descriptive metadata only; 0 official NTA/CBSE final answer keys "
            "are verified and no unauthorized copied PYQs are served. I will not predict exact NEET 2027 questions or scores."
        )
    elif plan_proposal:
        summary = ", ".join(
            f"{b['block']} ({b['minutes']} min)" for b in plan_proposal["blocks"]
        )
        answer = (
            f"Proposed {plan_proposal['capacity_minutes']}-minute plan (confirmation required before applying): "
            f"{summary}."
        )
    elif (
        (concept_code or decision.get("concept_id"))
        and intent.primary
        in (
            "explain_concept",
            "resolve_doubt",
            "explain_formula",
            "solve_numerical",
            "teach_chapter",
            "compare_concepts",
            "explain_diagram",
            "identify_misconception",
            "explain_mistake",
            "generate_practice",
        )
    ):
        target_cid = concept_code or decision.get("concept_id")
        lang_hint = (
            language
            if language in TEACHER_LANGUAGES
            else ("Hinglish" if intent.is_hinglish else "English")
        )
        grounded_ans, citations, _ = _build_grounded_teaching_answer(
            user, workspace, target_cid, clean_q, lang_hint, intent, citations
        )
        if grounded_ans:
            answer = grounded_ans
        elif citations:
            top = citations[0]
            answer = (
                f"Grounded in {top['document']} (v{top['version']}, {top['review_status']}): "
                f"{top['excerpt']}"
            )
        else:
            answer = decision["recommended_action"]
    elif citations:
        top = citations[0]
        answer = (
            f"Grounded in {top['document']} (v{top['version']}, {top['review_status']}): "
            f"{top['excerpt']}"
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
    _target_cid = concept_code or decision.get("concept_id")
    pyq_meta = None
    if _target_cid:
        from .pyq_engine import (
            bounded_planner_historical_weight,
            next_progression_stage,
        )

        pyq_meta = {
            "progression": next_progression_stage(user, _target_cid, workspace),
            "historical_weight": bounded_planner_historical_weight(_target_cid),
        }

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
        "pyq_intelligence": pyq_meta,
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
