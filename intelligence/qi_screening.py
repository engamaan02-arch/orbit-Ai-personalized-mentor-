"""Deterministic & heuristic quality screening for QuestionCandidate drafts.

Passing automated screening NEVER authorizes approval or student delivery.
"""

import math
import re
from collections import Counter

from study.validation import normalize

from .providers import terms, words
from .retrieval import unsafe

LEAK_CLUE_RE = re.compile(
    r"(?i)\b(?:answer\s*key|correct\s*(?:option|answer))\s*[:=]\s*[a-d]\b"
)
LAZY_OPTION_RE = re.compile(
    r"(?i)\b(?:all of the above|none of the above|both a and b)\b"
)
AMBIGUOUS_RE = re.compile(
    r"(?i)\b(?:maybe|probably|sometimes|roughly speaking|etc\.)\b"
)
NUM_UNIT_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*([A-Za-zΩµ/]+)?\s*$")
TOKEN_FORMULA_RE = re.compile(r"([A-Z][a-z]?)(\d*)")

STOP = frozenset(
    "a an the of in to at and for by is are was were with from on that this which what".split()
)


def _finding(severity: str, code: str, message: str) -> dict:
    return {"severity": severity, "code": code, "message": message}


def _parse_equation_side(side: str) -> tuple[Counter, int]:
    """Parse simple stoichiometry side like '2 H2 + O2' into atom counts & charge."""
    atoms = Counter()
    charge = 0
    for term in re.split(r"\s+\+\s+", side):
        part = term.strip()
        if not part:
            continue
        m = re.match(r"^(\d+)?\s*(.+)$", part)
        coeff = int(m.group(1)) if m.group(1) else 1
        species = m.group(2).strip()
        # Strip trailing simple charge markers like 2+, +, -, 2-
        cm = re.search(r"(\d*)([+-])$", species)
        if cm:
            mag = int(cm.group(1)) if cm.group(1) else 1
            charge += coeff * (mag if cm.group(2) == "+" else -mag)
            species = species[: cm.start()].strip()
        for el, cnt in TOKEN_FORMULA_RE.findall(species):
            atoms[el] += coeff * (int(cnt) if cnt else 1)
    return atoms, charge


def check_equation_balance(equation: str) -> list[dict]:
    """Check atom count & net charge balance for simple 'A + B -> C + D' equations."""
    if "->" not in equation:
        return [
            _finding(
                "Warning",
                "chem_eq_unsupported",
                "Equation format unsupported; review manually.",
            )
        ]
    left, right = equation.split("->", 1)
    la, lc = _parse_equation_side(left)
    ra, rc = _parse_equation_side(right)
    findings = []
    if la != ra:
        findings.append(
            _finding(
                "Error",
                "chem_unbalanced_atoms",
                f"Unbalanced atoms in equation: left={dict(la)} vs right={dict(ra)}.",
            )
        )
    if lc != rc:
        findings.append(
            _finding(
                "Error",
                "chem_unbalanced_charge",
                f"Unbalanced charge in equation: left={lc} vs right={rc}.",
            )
        )
    return findings


def _extract_numeric_unit(text: str):
    m = NUM_UNIT_RE.match(str(text or ""))
    if not m:
        return None, None
    return float(m.group(1)), (m.group(2) or "").strip()


def _check_physics(candidate: dict) -> list[dict]:
    findings = []
    meta = (candidate.get("provenance") or {}).get("meta") or {}
    formula = meta.get("formula")
    key_opt = (
        candidate["options"][candidate["key"]] if 0 <= candidate["key"] < 4 else ""
    )
    val, unit = _extract_numeric_unit(key_opt)

    if formula == "ohm":
        v, r = meta.get("V"), meta.get("R")
        if not isinstance(v, (int, float)) or not isinstance(r, (int, float)):
            findings.append(
                _finding(
                    "Warning",
                    "phy_params_missing",
                    "Missing numeric parameters; verify manually.",
                )
            )
            return findings
        if r == 0:
            findings.append(
                _finding(
                    "Error",
                    "phy_div_zero",
                    "Division by zero: resistance R cannot be 0.",
                )
            )
            return findings
        if r < 0:
            findings.append(
                _finding(
                    "Error",
                    "phy_invalid_param",
                    "Physically invalid negative ohmic resistance.",
                )
            )
            return findings
        expected = v / r
        if val is None or not math.isclose(val, expected, rel_tol=0.02, abs_tol=0.02):
            findings.append(
                _finding(
                    "Error",
                    "phy_answer_mismatch",
                    f"Ohm's law mismatch: expected {expected:.3g} A, got '{key_opt}'.",
                )
            )
        expected_unit = meta.get("unit", "A")
        if unit != expected_unit:
            findings.append(
                _finding(
                    "Warning",
                    "phy_unit_mismatch",
                    f"Expected SI unit '{expected_unit}' on answer option, found '{unit or 'missing'}'.",
                )
            )
    elif formula == "power":
        v, i_val = meta.get("V"), meta.get("I")
        if isinstance(v, (int, float)) and isinstance(i_val, (int, float)):
            expected = v * i_val
            if val is None or not math.isclose(
                val, expected, rel_tol=0.02, abs_tol=0.02
            ):
                findings.append(
                    _finding(
                        "Error",
                        "phy_answer_mismatch",
                        f"Power mismatch: expected {expected:.3g} W.",
                    )
                )
            if unit != "W":
                findings.append(
                    _finding("Warning", "phy_unit_mismatch", "Expected unit 'W'.")
                )
    elif re.search(r"\d", candidate.get("stem", "")):
        findings.append(
            _finding(
                "Warning",
                "phy_manual_review",
                "Numerical physics problem outside automated formula checks; specialist verification required.",
            )
        )
    return findings


def _check_chemistry(candidate: dict) -> list[dict]:
    findings = []
    meta = (candidate.get("provenance") or {}).get("meta") or {}
    formula = meta.get("formula")
    key_opt = (
        candidate["options"][candidate["key"]] if 0 <= candidate["key"] < 4 else ""
    )
    val, unit = _extract_numeric_unit(key_opt)

    if meta.get("equation"):
        findings.extend(check_equation_balance(meta["equation"]))

    if formula == "mole":
        mass, molar = meta.get("m"), meta.get("M")
        if not isinstance(mass, (int, float)) or not isinstance(molar, (int, float)):
            findings.append(
                _finding(
                    "Warning", "chem_params_missing", "Missing numeric parameters."
                )
            )
            return findings
        if molar <= 0 or mass < 0:
            findings.append(
                _finding("Error", "chem_invalid_param", "Invalid mass or molar mass.")
            )
            return findings
        expected = mass / molar
        if val is None or not math.isclose(val, expected, rel_tol=0.02, abs_tol=0.02):
            findings.append(
                _finding(
                    "Error",
                    "chem_answer_mismatch",
                    f"Mole calculation mismatch: expected {expected:.3g} mol, got '{key_opt}'.",
                )
            )
        if unit != meta.get("unit", "mol"):
            findings.append(
                _finding(
                    "Warning",
                    "chem_unit_mismatch",
                    f"Expected unit 'mol', got '{unit or 'missing'}'.",
                )
            )
    elif formula == "concentration":
        n, vol = meta.get("n"), meta.get("V")
        if isinstance(n, (int, float)) and isinstance(vol, (int, float)):
            if vol <= 0 or n < 0:
                findings.append(
                    _finding("Error", "chem_invalid_param", "Invalid volume or moles.")
                )
            else:
                expected = n / vol
                if val is None or not math.isclose(
                    val, expected, rel_tol=0.02, abs_tol=0.02
                ):
                    findings.append(
                        _finding(
                            "Error",
                            "chem_answer_mismatch",
                            f"Molarity mismatch: expected {expected:.3g} M.",
                        )
                    )
                if unit != "M":
                    findings.append(
                        _finding("Warning", "chem_unit_mismatch", "Expected unit 'M'.")
                    )
    elif re.search(r"\d", candidate.get("stem", "")):
        findings.append(
            _finding(
                "Warning",
                "chem_manual_review",
                "Chemistry calculation outside supported deterministic checks; specialist review required.",
            )
        )
    return findings


def _check_biology(candidate: dict, source_texts: list[str]) -> list[dict]:
    findings = []
    if not source_texts:
        findings.append(
            _finding(
                "Error",
                "bio_missing_evidence",
                "Biological factual claims require explicit cited source evidence.",
            )
        )
        return findings
    key_opt = (
        candidate["options"][candidate["key"]] if 0 <= candidate["key"] < 4 else ""
    )
    claim_terms = set(terms(key_opt)) - STOP
    source_terms = set(terms(" ".join(source_texts))) - STOP
    if claim_terms:
        overlap = len(claim_terms.intersection(source_terms)) / len(claim_terms)
        if overlap < 0.5:
            findings.append(
                _finding(
                    "Warning",
                    "bio_unsupported_claim",
                    f"Only {overlap:.0%} of answer terms match cited source evidence; verify factual accuracy.",
                )
            )
    if re.search(r"(?i)\b(diagram|figure|labeled)\b", candidate.get("stem", "")):
        findings.append(
            _finding(
                "Warning",
                "bio_diagram_review",
                "References a diagram; confirm authorized rights-cleared asset before approval.",
            )
        )
    return findings


def screen_candidate(
    candidate: dict, *, source_texts: list[str] | None = None
) -> tuple[str, list[dict]]:
    """Run structural, distractor, safety, and subject-specific checks."""
    findings: list[dict] = []
    stem = str(candidate.get("stem") or "").strip()
    options = candidate.get("options")
    key = candidate.get("key")
    explanation = str(candidate.get("explanation") or "").strip()

    if not stem or not explanation:
        findings.append(
            _finding("Error", "missing_text", "Stem and explanation are required.")
        )
    if unsafe(stem) or unsafe(explanation):
        findings.append(
            _finding(
                "Error", "unsafe_text", "Prompt-injection or unsafe pattern detected."
            )
        )

    if not isinstance(options, list) or len(options) != 4:
        findings.append(
            _finding("Error", "invalid_options", "Exactly 4 options are required.")
        )
        return "Failed", findings

    norm_opts = [normalize(str(o)) for o in options]
    if any(not o for o in norm_opts):
        findings.append(
            _finding("Error", "empty_option", "All options must be non-empty.")
        )
    if len(set(norm_opts)) != 4:
        findings.append(
            _finding("Error", "duplicate_options", "Duplicate answer options detected.")
        )

    if type(key) is not int or key not in range(4):
        findings.append(
            _finding("Error", "invalid_key", "Correct answer index must be 0–3.")
        )
        return "Failed", findings

    # Ambiguous equivalent numeric options (multiple potentially correct answers)
    parsed_nums = [_extract_numeric_unit(o) for o in options]
    if all(v is not None for v, _ in parsed_nums):
        seen_vals = {}
        for idx, (v, u) in enumerate(parsed_nums):
            bucket = (round(v, 4), u)
            if bucket in seen_vals:
                findings.append(
                    _finding(
                        "Error",
                        "multiple_correct_options",
                        f"Options {seen_vals[bucket]} and {idx} have equivalent numeric values/units.",
                    )
                )
            seen_vals[bucket] = idx

    # Formatting / clue / bias heuristics
    for text in [stem, *options]:
        if LEAK_CLUE_RE.search(str(text)):
            findings.append(
                _finding(
                    "Error",
                    "key_clue_leak",
                    "Answer-key annotation inside stem or option.",
                )
            )
        if unsafe(str(text)):
            findings.append(
                _finding(
                    "Error", "unsafe_text", "Unsafe or injection pattern inside option."
                )
            )
    for o in options:
        if LAZY_OPTION_RE.search(str(o)):
            findings.append(
                _finding(
                    "Warning", "lazy_distractor", "Avoid 'all/none of the above' clues."
                )
            )
            break
    if AMBIGUOUS_RE.search(stem):
        findings.append(
            _finding(
                "Warning",
                "ambiguous_wording",
                "Ambiguous qualifier found in question stem.",
            )
        )

    # Length bias heuristic
    lens = [len(str(o)) for o in options]
    other_avg = sum(length for i, length in enumerate(lens) if i != key) / 3
    if other_avg > 0 and lens[key] > max(other_avg * 2.2, other_avg + 30):
        findings.append(
            _finding(
                "Warning",
                "answer_length_bias",
                "Correct option is noticeably longer than distractors.",
            )
        )

    # Contradictory explanation check (correct answer's key terms/stems absent from explanation)
    exp_words = set(words(explanation)) - STOP
    key_words = set(words(options[key])) - STOP
    exp_stems = {w.rstrip("s") for w in exp_words}
    key_stems = {w.rstrip("s") for w in key_words}
    irregular = {
        "mitochondrion": {"mitochondria", "mitochondrial"},
        "halves": {"half"},
        "prokaryote": {"prokaryotic", "prokaryotes"},
        "eukaryote": {"eukaryotic", "eukaryotes"},
        "lysosome": {"lysosomal", "lysosomes"},
        "ribosome": {"ribosomal", "ribosomes"},
        "chloroplast": {"chloroplasts", "photosynthetic"},
    }
    expanded_key = set(key_words) | key_stems
    for kw in key_words:
        expanded_key |= irregular.get(kw, set())
    if (
        key_words
        and not expanded_key.intersection(exp_words | exp_stems)
        and not re.search(r"\d", options[key])
    ):
        findings.append(
            _finding(
                "Warning",
                "explanation_alignment",
                "Correct option shares no key words with explanation; check for contradiction.",
            )
        )

    # Subject-specific deterministic + heuristic checks
    subject = candidate.get("subject")
    if subject == "Physics":
        findings.extend(_check_physics(candidate))
    elif subject == "Chemistry":
        findings.extend(_check_chemistry(candidate))
    elif subject == "Biology":
        findings.extend(_check_biology(candidate, source_texts or []))

    # Missing citations check
    if not candidate.get("source_citations"):
        findings.append(
            _finding("Warning", "missing_citation", "No source citation attached.")
        )

    if any(f["severity"] == "Error" for f in findings):
        return "Failed", findings
    if any(f["severity"] == "Warning" for f in findings):
        return "Warnings", findings
    return "Passed", findings
