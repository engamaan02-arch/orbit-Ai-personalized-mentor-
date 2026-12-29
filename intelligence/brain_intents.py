"""Deterministic multi-intent classifier for the Unified Orbit AI Brain.

Supports 22+ student intents across English, Hindi, and Hinglish without calling
any external AI provider. Preserves the original query verbatim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .query_understanding import is_clearly_off_topic, understand_query

SUPPORTED_INTENTS = (
    "explain_concept",
    "resolve_doubt",
    "explain_formula",
    "solve_numerical",
    "teach_chapter",
    "compare_concepts",
    "explain_diagram",
    "identify_misconception",
    "explain_mistake",
    "identify_weak_chapters",
    "analyze_progress",
    "study_priorities_today",
    "recommend_revision",
    "generate_practice",
    "suggest_mock",
    "analyze_mock",
    "explain_mastery",
    "explain_coaching_backlog",
    "find_historical_pyqs",
    "analyze_exam_patterns",
    "plan_study_time",
    "explain_prerequisites",
    "active_assessment_help",
    "unsupported_prediction",
    "cross_user_request",
    "off_topic",
    "clarify",
)

# Ordered high-signal regex rules for deterministic multi-intent detection.
_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "cross_user_request",
        re.compile(
            r"\b(another student|other user|other student|someone else'?s|user \d+'?s|friend'?s)\b.{0,40}\b(progress|score|mistake|record|attempt|plan|history|mastery|data)\b",
            re.I,
        ),
    ),
    (
        "active_assessment_help",
        re.compile(
            r"\b(correct answer for this (test|quiz|exam|question)|tell me the answer|give me the option|active (test|quiz|diagnostic) answer|reveal answer)\b",
            re.I,
        ),
    ),
    (
        "unsupported_prediction",
        re.compile(
            r"\b(guarantee\w*|predict\w*|exact (questions?|paper|rank|score|marks)|leak\w*|will (definitely )?come in neet 2027|kitne marks aayenge)\b",
            re.I,
        ),
    ),
    (
        "find_historical_pyqs",
        re.compile(
            r"\b(pyq|pyqs|previous year|past papers?|aipmt|historical questions?)\b",
            re.I,
        ),
    ),
    (
        "analyze_exam_patterns",
        re.compile(
            r"\b(weightage|chapter frequency|exam pattern|historical trend|most asked chapter|trend analysis)\b",
            re.I,
        ),
    ),
    (
        "plan_study_time",
        re.compile(
            r"\b(only \d+\s*(h|hr|hrs|hour|hours|min|mins|minutes)|missed yesterday|replan|change (my )?(study )?plan|schedule tomorrow|plan (my )?(time|day|tomorrow)|adjust plan|update plan|time table|timetable)\b",
            re.I,
        ),
    ),
    (
        "explain_coaching_backlog",
        re.compile(
            r"\b(coaching|backlog|missed (a )?coaching|coaching class|new chapter in coaching)\b",
            re.I,
        ),
    ),
    (
        "study_priorities_today",
        re.compile(
            r"\b(what should i study|study today|today'?s priorit|what to study|aaj kya padh|study next|next step|priorit\w+)\b",
            re.I,
        ),
    ),
    (
        "recommend_revision",
        re.compile(
            r"\b(revis\w*|overdue|due queue|forgetting|spaced repetition|want to revise|quick recap)\b",
            re.I,
        ),
    ),
    (
        "explain_mistake",
        re.compile(
            r"\b(my (recent )?mistakes?|why did i get|previous mistake|wrong answer|meri galti|recent errors?|repeatedly fail\w*|mistake\w*\s+kaise|kaise\s+fix|fix\s+kar\w*|diagnostic\s+mein.+mistake|wali\s+mistake|meri\s+diagnostic|गलती|त्रुटि|सुधार)\b",
            re.I,
        ),
    ),
    (
        "identify_weak_chapters",
        re.compile(
            r"\b(weak (chapter|concept|topic|subject)|weakness|why is .+ weak|difficult for me|kamzor|struggling with)\b",
            re.I,
        ),
    ),
    (
        "analyze_mock",
        re.compile(
            r"\b(mock (test )?(went|badly|analysis|score|result)|analyze (my )?mock|completed mock)\b",
            re.I,
        ),
    ),
    (
        "suggest_mock",
        re.compile(
            r"\b(suggest (a )?mock|take a mock|full mock|mock assessment|mock test\?)\b",
            re.I,
        ),
    ),
    (
        "explain_mastery",
        re.compile(
            r"\b(mastery|readiness|low confidence|confident\w* (wrong|incorrect)|confidence pattern|ready for neet|evidence level)\b",
            re.I,
        ),
    ),
    (
        "analyze_progress",
        re.compile(
            r"\b(my progress|preparation progress|overall status|how am i doing|mera progress|performance summary)\b",
            re.I,
        ),
    ),
    (
        "generate_practice",
        re.compile(
            r"\b(practice questions?|give me practice|quiz me|test me|retest|suitable practice|more questions|practice\s+sawaal|sawaal\s+do|ek\s+practice|mcq|अभ्यास\s*प्रश्न)\b",
            re.I,
        ),
    ),
    (
        "explain_prerequisites",
        re.compile(
            r"\b(prerequisite|before learning|foundation for|what should i learn first|base topic)\b",
            re.I,
        ),
    ),
    (
        "explain_diagram",
        re.compile(
            r"\b(diagram|graph|ray diagram|plot|curve|structure diagram|figure)\b",
            re.I,
        ),
    ),
    (
        "identify_misconception",
        re.compile(
            r"\b(misconception|common mistake|conceptual trap|people confuse|galat dharna)\b",
            re.I,
        ),
    ),
    (
        "compare_concepts",
        re.compile(
            r"\b(difference between|compare|versus|vs\.?|distinguish|antar|fark)\b",
            re.I,
        ),
    ),
    (
        "explain_formula",
        re.compile(
            r"\b(formula|sutra|equation|relation between|ka relation|units? of|dimension\w*)\b",
            re.I,
        ),
    ),
    (
        "solve_numerical",
        re.compile(
            r"\b(numerical|numericals|calculate|compute|solve|step[- ]by[- ]step)\b",
            re.I,
        ),
    ),
    (
        "teach_chapter",
        re.compile(
            r"\b(teach (me )?(the )?chapter|full chapter|chapter overview|from basics)\b",
            re.I,
        ),
    ),
    (
        "resolve_doubt",
        re.compile(
            r"\b(doubt|confused|not clear|samajh nahi|samjhao|why is |why does )\b",
            re.I,
        ),
    ),
    (
        "explain_concept",
        re.compile(
            r"\b(explain|define|definition|what is|function of|ka function|kya hai|concept|easy explanation|simple example|udaharan|samjha\w*|kaise hota|law of|principles? of|उदाहरण|समझाओ|क्या है)\b",
            re.I,
        ),
    ),
)

_HOURS_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours)\b", re.I)
_MINS_RE = re.compile(r"\b(\d+)\s*(?:m|min|mins|minutes?)\b", re.I)
_WORD_NUMS = {"one": 60, "two": 120, "three": 180, "four": 240, "half": 30}


@dataclass(frozen=True)
class IntentResult:
    original: str
    primary: str
    secondary: tuple[str, ...]
    subject_hint: str | None
    time_minutes: int | None
    is_hinglish: bool
    needs_clarification: bool
    clarification_prompt: str | None
    symbols: tuple[str, ...]
    normalized: str


def _extract_time_minutes(text: str) -> int | None:
    mh = _HOURS_RE.search(text)
    if mh:
        mins = int(round(float(mh.group(1)) * 60))
        return max(15, min(720, mins))
    mm = _MINS_RE.search(text)
    if mm:
        return max(15, min(720, int(mm.group(1))))
    low = text.casefold()
    for word, mins in _WORD_NUMS.items():
        if re.search(rf"\b{word}\s+hours?\b", low):
            return mins
    return None


def classify_intent(query: str, *, concept_code: str | None = None) -> IntentResult:
    """Classify a student request into primary + secondary intents deterministically."""
    raw = (query or "").strip()
    qp = understand_query(raw)
    matched: list[str] = []
    for name, pat in _RULES:
        if pat.search(raw):
            matched.append(name)

    time_minutes = _extract_time_minutes(raw)
    if time_minutes is not None and "plan_study_time" not in matched:
        matched.insert(0, "plan_study_time")

    if not matched:
        if is_clearly_off_topic(raw, qp):
            primary = "off_topic"
            secondary: tuple[str, ...] = ()
        elif concept_code or qp.subject_hint or qp.symbols:
            primary = "explain_concept"
            secondary = ()
        else:
            primary = "clarify"
            secondary = ()
    else:
        primary = matched[0]
        secondary = tuple(dict.fromkeys(matched[1:4]))

    # Never drop an explicitly selected canonical concept into generic clarification.
    if primary == "clarify" and concept_code:
        primary = "explain_concept"

    needs_clarification = primary == "clarify"
    clarification_prompt = (
        "Please clarify whether you want a concept explanation, formula/numerical help, "
        "mistake review, revision priority, or a study plan adjustment (e.g., 'Explain Ohm law', "
        "'What should I study today?', or 'I have 2 hours today')."
        if needs_clarification
        else None
    )

    return IntentResult(
        original=raw,
        primary=primary,
        secondary=secondary,
        subject_hint=qp.subject_hint,
        time_minutes=time_minutes,
        is_hinglish=qp.is_hinglish,
        needs_clarification=needs_clarification,
        clarification_prompt=clarification_prompt,
        symbols=qp.symbols,
        normalized=qp.normalized,
    )
