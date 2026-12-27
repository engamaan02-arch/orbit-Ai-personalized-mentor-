"""Configurable offline generation strategies and transparent difficulty estimation."""

from dataclasses import dataclass

SCHEMA_VERSION = "qcandidate-v1"
POLICY_VERSION = "qgen-v1"
MAX_BATCH_SIZE = 5


@dataclass(frozen=True)
class StrategySpec:
    key: str
    label: str
    default_purpose: str
    description: str
    focus_steps: int


STRATEGIES: dict[str, StrategySpec] = {
    "foundational": StrategySpec(
        key="foundational",
        label="Foundational concept",
        default_purpose="Diagnostic",
        description="Core definition, terminology, and direct unit recall.",
        focus_steps=1,
    ),
    "conceptual": StrategySpec(
        key="conceptual",
        label="Conceptual understanding",
        default_purpose="Practice",
        description="Qualitative cause-effect relationships without heavy arithmetic.",
        focus_steps=2,
    ),
    "application": StrategySpec(
        key="application",
        label="Application",
        default_purpose="Practice",
        description="Apply one or more rules to a new synthetic scenario.",
        focus_steps=3,
    ),
    "numerical": StrategySpec(
        key="numerical",
        label="Numerical problem",
        default_purpose="Practice",
        description="Formula substitution, SI unit conversion, and bounded rounding.",
        focus_steps=2,
    ),
    "misconception": StrategySpec(
        key="misconception",
        label="Misconception-focused",
        default_purpose="Diagnostic",
        description="Distractors explicitly model common student errors.",
        focus_steps=2,
    ),
    "prerequisite_probe": StrategySpec(
        key="prerequisite_probe",
        label="Prerequisite probe",
        default_purpose="Diagnostic",
        description="Check an upstream foundation required for a target concept.",
        focus_steps=1,
    ),
    "corrective": StrategySpec(
        key="corrective",
        label="Corrective practice",
        default_purpose="Guided",
        description="Step-guided item supporting a recent error recovery.",
        focus_steps=2,
    ),
    "retest": StrategySpec(
        key="retest",
        label="Independent retest",
        default_purpose="Retest",
        description="Fresh family testing the same objective after correction.",
        focus_steps=2,
    ),
    "retention": StrategySpec(
        key="retention",
        label="Delayed retention",
        default_purpose="Retention",
        description="Distinct delayed retrieval check to verify durability.",
        focus_steps=2,
    ),
}

STRATEGY_CHOICES = [(k, s.label) for k, s in STRATEGIES.items()]


def estimate_difficulty(
    *,
    prerequisites_count: int,
    reasoning_steps: int,
    has_calculation: bool,
    distractor_similarity: float,
    stem_length: int,
    application_depth: int = 1,
) -> dict:
    """Transparent heuristic difficulty estimate (NEVER calibrated IRT)."""
    score = 0
    factors = []
    if prerequisites_count >= 2:
        score += 2
        factors.append(f"{prerequisites_count} prerequisites")
    elif prerequisites_count == 1:
        score += 1
        factors.append("1 prerequisite")
    if reasoning_steps >= 3:
        score += 2
        factors.append(f"{reasoning_steps} reasoning steps")
    elif reasoning_steps == 2:
        score += 1
        factors.append("2 reasoning steps")
    if has_calculation:
        score += 1
        factors.append("numerical calculation")
    if distractor_similarity >= 0.7:
        score += 1
        factors.append("high distractor similarity")
    if stem_length > 220:
        score += 1
        factors.append("longer reading load")
    if application_depth >= 2:
        score += 1
        factors.append("multi-concept application")

    if score <= 2:
        label = "Easy"
    elif score <= 4:
        label = "Medium"
    else:
        label = "Hard"
    return {
        "difficulty": label,
        "score": score,
        "calibrated": False,
        "uncertainty": "Heuristic estimate only — no empirical IRT/psychometric calibration.",
        "rationale": f"Estimated {label} (score {score}) from: "
        + (", ".join(factors) or "minimal baseline load")
        + ".",
    }


def synthesize_offline_candidate(
    *,
    subject: str,
    concept_code: str,
    concept_name: str,
    strategy_key: str,
    purpose: str,
    chunk_text: str,
    index: int,
) -> dict:
    """Deterministic synthetic fixture generator for offline engineering checks only."""
    if subject == "Physics":
        v = 6 + index * 2
        r = 3
        i_val = round(v / r, 2)
        return {
            "stem": (
                f"A synthetic ohmic resistor of resistance {r} ohm is connected across "
                f"a constant potential difference of {v} V. What is the steady current?"
            ),
            "options": [
                f"{round(i_val, 2):g} A",
                f"{round(v * r, 2):g} A",
                f"{round(r / v, 2):g} A",
                f"{round(i_val + 1, 2):g} A",
            ],
            "key": 0,
            "explanation": f"By Ohm's law, I = V / R = {v} V / {r} ohm = {i_val:g} A.",
            "steps": [
                f"Given: V = {v} V, R = {r} ohm.",
                "Formula: I = V / R.",
                f"Compute: {v} / {r} = {i_val:g} A.",
            ],
            "misconception_tags": ["Formula inversion (R/V)", "Multiplying V*R"],
            "prerequisite_tags": [],
            "meta": {"formula": "ohm", "V": v, "R": r, "unit": "A"},
        }
    if subject == "Chemistry":
        mass = 18 * (index + 2)
        molar = 18
        moles = round(mass / molar, 2)
        return {
            "stem": (
                f"How many moles of water (molar mass {molar} g/mol) are present in "
                f"{mass} g of pure water?"
            ),
            "options": [
                f"{moles:g} mol",
                f"{moles + 1:g} mol",
                f"{mass * molar:g} mol",
                f"{round(molar / mass, 2):g} mol",
            ],
            "key": 0,
            "explanation": f"n = m / M = {mass} g / {molar} g/mol = {moles:g} mol.",
            "steps": [
                f"Given: mass m = {mass} g, molar mass M = {molar} g/mol.",
                "Formula: n = m / M.",
                f"Compute: {mass} / {molar} = {moles:g} mol.",
            ],
            "misconception_tags": ["Multiplying m*M", "Inverting M/m"],
            "prerequisite_tags": [],
            "meta": {
                "formula": "mole",
                "m": mass,
                "M": molar,
                "unit": "mol",
                "equation": "2 H2 + O2 -> 2 H2O",
            },
        }
    # Biology (strictly grounded in provided chunk excerpt)
    snippet = chunk_text.strip().rstrip(".")
    return {
        "stem": (
            f"Based strictly on the cited {concept_name} passage, which statement is accurate?"
        ),
        "options": [
            snippet[:180],
            f"{concept_name} performs no biological function described in the source.",
            f"{concept_name} replaces all other cell organelles completely.",
            f"{concept_name} occurs only in non-living metallic crystals.",
        ],
        "key": 0,
        "explanation": f"The cited source directly states: {snippet}.",
        "steps": [
            "Read the cited biological statement verbatim.",
            "Eliminate options contradicting the source.",
        ],
        "misconception_tags": ["Overgeneralizing function"],
        "prerequisite_tags": [],
        "meta": {"formula": "bio_claim", "claim": snippet[:180]},
    }
