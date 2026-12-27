"""Declarative registry for the 9 Phase 5B teaching modes and adaptive strategy."""

from dataclasses import dataclass

from .providers import DataClass

RESPONSE_KEYS = frozenset(
    {
        "mode",
        "explanation",
        "key_concepts",
        "guided_steps",
        "hint",
        "citations",
        "evidence_available",
        "uncertainty",
        "proposed_actions",
        "follow_up",
        "difficulty_used",
        "language",
        "offline_guidance",
        "strategy",
    }
)

LANGUAGES = ("English", "Hindi", "Hinglish")
DIFFICULTIES = ("Foundational", "Standard", "Exam")
HINT_STYLES = ("Socratic", "Direct")

PROPOSAL_TYPES = frozenset(
    {
        "open_map",
        "open_learning",
        "open_planner",
        "open_review",
        "open_practice",
        "open_diagnostics",
    }
)


@dataclass(frozen=True)
class ModeSpec:
    key: str
    label: str
    description: str
    gateway_purpose: str
    requires_evidence: bool
    allows_guided_only: bool
    max_history_turns: int
    max_history_bytes: int
    external_data_class: DataClass
    allowed_proposals: tuple[str, ...]
    supports_hint_ladder: bool = False
    text_only_media: bool = False


MODES: dict[str, ModeSpec] = {
    "learn_basics": ModeSpec(
        key="learn_basics",
        label="Learn from basics",
        description="Start from core definitions, terminology, and reviewed prerequisites.",
        gateway_purpose="explain",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_map", "open_learning", "open_practice"),
    ),
    "doubt": ModeSpec(
        key="doubt",
        label="Explain a doubt",
        description="Resolve a specific question grounded in approved passages and flag false premises.",
        gateway_purpose="doubt",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_map", "open_learning", "open_practice"),
    ),
    "hint": ModeSpec(
        key="hint",
        label="Give a hint",
        description="Progressive 3-step hint ladder without revealing final answers.",
        gateway_purpose="explain",
        requires_evidence=True,
        allows_guided_only=True,
        max_history_turns=6,
        max_history_bytes=2000,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_practice", "open_learning"),
        supports_hint_ladder=True,
    ),
    "numerical": ModeSpec(
        key="numerical",
        label="Guide a numerical",
        description="Step-by-step setup: given values, relation, SI units, and checks.",
        gateway_purpose="numerical",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_practice", "open_learning", "open_map"),
        supports_hint_ladder=True,
    ),
    "mistake": ModeSpec(
        key="mistake",
        label="Explain a mistake",
        description="Unpack a recorded mistake, likely misconception, and corrective step.",
        gateway_purpose="mistake",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_review", "open_learning", "open_map"),
    ),
    "quick_revision": ModeSpec(
        key="quick_revision",
        label="Quick revision",
        description="Concise retrieval recap tailored to due or reopened concepts.",
        gateway_purpose="revision",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=4,
        max_history_bytes=1600,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_learning", "open_planner", "open_practice"),
    ),
    "socratic": ModeSpec(
        key="socratic",
        label="Conceptual follow-up",
        description="One probing question at a time to test reasoning before concluding.",
        gateway_purpose="explain",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_practice", "open_learning", "open_map"),
    ),
    "diagram": ModeSpec(
        key="diagram",
        label="Explain a diagram",
        description="Text and caption-grounded diagram guidance. Live pixel upload is disabled.",
        gateway_purpose="explain",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=4,
        max_history_bytes=1600,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_map", "open_learning"),
        text_only_media=True,
    ),
    "why_wrong": ModeSpec(
        key="why_wrong",
        label="Why answer is incorrect",
        description="Compare a submitted (non-locked) answer against the grounded principle.",
        gateway_purpose="mistake",
        requires_evidence=True,
        allows_guided_only=False,
        max_history_turns=6,
        max_history_bytes=2400,
        external_data_class=DataClass.PRIVATE,
        allowed_proposals=("open_review", "open_learning", "open_map"),
    ),
}

MODE_CHOICES = [(k, spec.label) for k, spec in MODES.items()]


LANG_COPY = {
    "English": {
        "offline_label": "Offline source-grounded guidance (no external AI call)",
        "uncertain_demo": "Demo workspace · unverified sample content",
        "uncertain_reviewed": "Reviewed excerpt only · verify applicability",
        "premise_note": "Check the premise against the cited source before proceeding.",
        "prereq_note": "Review prerequisite first",
        "follow_up_basic": "In your own words, what is the key relationship stated in this passage?",
        "follow_up_socratic": "If one quantity in this relation doubles while others stay constant, what must happen?",
        "follow_up_revision": "Close this panel and write the definition from memory, then check the source.",
        "follow_up_numerical": "List the given quantities with SI units before substituting values.",
        "follow_up_mistake": "What exact step differed from the principle in the cited passage?",
        "follow_up_hint": "Try the next step on paper using this cue before asking for another hint.",
        "follow_up_diagram": "Sketch the labels mentioned in the passage and trace each connection.",
        "steps_foundational": [
            "Read the core definition and units in the cited excerpt.",
            "Underline the key terms and how they relate.",
            "Check any prerequisite concept listed below before solving problems.",
        ],
        "steps_standard": [
            "Identify the governing relation in the cited excerpt.",
            "Separate known quantities, unknowns, and SI units.",
            "Verify your reasoning with an independent practice question.",
        ],
        "steps_exam": [
            "Recall the exact relation and boundary conditions.",
            "Watch for unit-conversion or sign traps.",
            "Confirm retention via a fresh independent check.",
        ],
    },
    "Hindi": {
        "offline_label": "ऑफ़लाइन स्रोत-आधारित मार्गदर्शन (कोई बाहरी AI कॉल नहीं)",
        "uncertain_demo": "Demo workspace · असत्यापित नमूना सामग्री",
        "uncertain_reviewed": "केवल समीक्षित अंश · उपयोगिता स्वयं जांचें",
        "premise_note": "आगे बढ़ने से पहले मूल स्रोत के साथ अपनी धारणा की जांच करें।",
        "prereq_note": "पहले आधारभूत अवधारणा दोहराएं",
        "follow_up_basic": "अपने शब्दों में बताएं कि इस अंश में मुख्य संबंध क्या है?",
        "follow_up_socratic": "यदि एक राशि दोगुनी हो और बाकी स्थिर रहें, तो परिणाम क्या होगा?",
        "follow_up_revision": "स्रोत बंद करके परिभाषा याद से लिखें, फिर मिलान करें।",
        "follow_up_numerical": "मान रखने से पहले दी गई राशियां और उनकी SI इकाइयां लिखें।",
        "follow_up_mistake": "आपके चरण में स्रोत के सिद्धांत से कौन-सा अंतर आया?",
        "follow_up_hint": "अगला हिंट मांगने से पहले इस संकेत से अगला चरण स्वयं हल करें।",
        "follow_up_diagram": "अंश में दिए गए लेबल कागज़ पर बनाकर हर संबंध को जोड़ें।",
        "steps_foundational": [
            "उद्धृत अंश की मुख्य परिभाषा और इकाइयां पढ़ें।",
            "मुख्य शब्दों और उनके संबंध को रेखांकित करें।",
            "प्रश्न हल करने से पहले आवश्यक पूर्व-अवधारणा जांचें।",
        ],
        "steps_standard": [
            "उद्धृत अंश से लागू नियम या सूत्र पहचानें।",
            "ज्ञात राशियां, अज्ञात राशि और SI इकाइयां अलग लिखें।",
            "स्वतंत्र अभ्यास प्रश्न से अपनी समझ जांचें।",
        ],
        "steps_exam": [
            "सटीक नियम और उसकी सीमा शर्तें दोहराएं।",
            "इकाई परिवर्तन और चिह्न (sign) की त्रुटियों से बचें।",
            "नए स्वतंत्र प्रश्न से अवधारण (retention) की पुष्टि करें।",
        ],
    },
    "Hinglish": {
        "offline_label": "Offline source-grounded guidance (koi external AI call nahi)",
        "uncertain_demo": "Demo workspace · unverified sample content",
        "uncertain_reviewed": "Reviewed excerpt only · applicability zaroor check karein",
        "premise_note": "Aage badhne se pehle apne assumption ko cited source se match karein.",
        "prereq_note": "Pehle prerequisite concept revise karein",
        "follow_up_basic": "Apne words mein batao: is passage ka main relation kya hai?",
        "follow_up_socratic": "Agar ek quantity double ho jaye aur baaki constant rahein, to kya change hoga?",
        "follow_up_revision": "Passage hide karke definition yaad se likho, phir source se compare karo.",
        "follow_up_numerical": "Formula lagane se pehle given values aur SI units note karo.",
        "follow_up_mistake": "Aapke step aur cited principle mein exact kya difference tha?",
        "follow_up_hint": "Next hint maangne se pehle is cue se ek step khud try karo.",
        "follow_up_diagram": "Passage ke labels paper par draw karke har connection trace karo.",
        "steps_foundational": [
            "Cited excerpt ki basic definition aur units dhyan se padho.",
            "Key terms mark karo aur dekho woh kaise linked hain.",
            "Numerical try karne se pehle prerequisite concept check karo.",
        ],
        "steps_standard": [
            "Passage se exact governing rule ya formula identify karo.",
            "Given values, required quantity aur SI units alag likho.",
            "Independent practice question se apni samajh test karo.",
        ],
        "steps_exam": [
            "Exact formula aur boundary conditions quickly recall karo.",
            "Unit conversion aur sign traps check karo.",
            "Fresh independent check se retention confirm karo.",
        ],
    },
}


def get_mode(key: str) -> ModeSpec | None:
    return MODES.get(key)


def select_strategy(context: dict, mode_key: str, pref_difficulty: str) -> dict:
    """Deterministic teaching strategy from verified Orbit state.

    Never writes mastery and never treats missing evidence as weakness.
    """
    mastery = context.get("mastery") or {}
    state = mastery.get("state", "Unassessed")
    reopened = bool(mastery.get("reopened"))
    misses = int(mastery.get("misses") or 0)
    sufficient = bool(mastery.get("sufficient"))
    retained = bool(mastery.get("retained"))
    ready = bool(mastery.get("ready"))
    prereq_gaps = context.get("prerequisite_gaps") or []

    if state in ("Unassessed", "Insufficient evidence"):
        strategy = "foundational_intro"
        difficulty = "Foundational"
        note = "Concept is unassessed — starting with foundational terms (not marked weak)."
    elif reopened or misses >= 2:
        strategy = "alternate_corrective"
        difficulty = "Foundational"
        note = "Repeated misses observed — switching to a step-by-step corrective approach."
    elif prereq_gaps:
        strategy = "prerequisite_first"
        difficulty = "Foundational"
        note = "Reviewed prerequisite gap flagged — addressing foundations before target depth."
    elif state in ("Learning", "Conflicting evidence") or misses == 1:
        strategy = "misconception_focus"
        difficulty = "Standard"
        note = "Mixed or developing evidence — clarifying potential misconceptions carefully."
    elif sufficient and (ready or not retained):
        strategy = "retrieval_revision"
        difficulty = pref_difficulty if pref_difficulty in DIFFICULTIES else "Standard"
        note = "Independent evidence exists — prioritizing retrieval practice and retention."
    elif sufficient and retained:
        strategy = "deepening_concise"
        difficulty = "Exam"
        note = "Retained under current policy — offering concise recap or deeper follow-up."
    else:
        strategy = "balanced_scaffold"
        difficulty = pref_difficulty if pref_difficulty in DIFFICULTIES else "Standard"
        note = "Building developing evidence with source-grounded steps."

    # Honor explicit student preference when safe for the selected mode.
    if mode_key == "quick_revision" and sufficient:
        difficulty = "Exam"
    elif mode_key == "learn_basics" and state in (
        "Unassessed",
        "Insufficient evidence",
    ):
        difficulty = "Foundational"
    elif pref_difficulty == "Foundational" and difficulty == "Exam":
        difficulty = "Standard"

    return {
        "name": strategy,
        "difficulty": difficulty,
        "note": note,
        "based_on_state": state,
    }
