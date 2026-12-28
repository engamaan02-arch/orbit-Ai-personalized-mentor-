"""Phase 5E Historical NEET Intelligence pipeline (deterministic, zero external AI).

Covers:
- Resumable JSON validation & provenance enforcement
- Multi-version official answer-key matching (provisional -> final -> revised, dropped, multiple_accepted)
- Cross-language / cross-paper-code / cross-year question deduplication (preserving occurrences)
- Pattern taxonomy & transparent heuristic difficulty estimation (NOT empirical IRT)
- Chronological backtesting harness (strict future-leakage prevention vs uniform baseline)
"""

from collections import Counter, defaultdict
from typing import Any

from study.validation import digest, normalize

QUESTION_TAXONOMY = frozenset(
    {
        "Direct factual recall",
        "Conceptual understanding",
        "Numerical calculation",
        "Formula application",
        "Statement-based",
        "Assertion-reason",
        "Match-the-column",
        "Diagram interpretation",
        "Graph interpretation",
        "Experimental reasoning",
        "Multi-concept application",
        "Scientific exceptions",
        "Sequence and classification",
        "Reaction and mechanism reasoning",
        "Misconception-targeted",
    }
)

KEY_RANK = {
    "pending": 0,
    "provisional": 1,
    "official": 2,
    "revised": 3,
    "multiple_accepted": 4,
    "dropped": 5,
}


def resolve_effective_answer_keys(
    key_versions: list[dict[str, Any]],
) -> dict[tuple, dict[str, Any]]:
    """Select the highest authoritative official key per (exam_id, question_number)
    while preserving full immutable version history."""
    grouped: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
    for rec in key_versions:
        if rec.get("status") not in KEY_RANK:
            raise ValueError("Unknown key status")
        if rec.get("data_origin") == "authorized_pyq" and not (
            rec.get("paper_code") and rec.get("language") and rec.get("source_url")
        ):
            raise ValueError("Acquired key requires paper, language and source")
        k = (str(rec["exam_id"]), int(rec["question_number"]))
        if rec.get("paper_code") or rec.get("language"):
            if not rec.get("paper_code") or not rec.get("language"):
                raise ValueError("Paper and language are both required for scoped keys")
            k = (k[0], rec["paper_code"], rec["language"], k[1])
        grouped[k].append(rec)

    resolved: dict[tuple, dict[str, Any]] = {}
    for k, versions in grouped.items():
        ordered = sorted(
            versions,
            key=lambda r: (
                KEY_RANK[r["status"]] >= KEY_RANK["official"],
                int(r.get("revision_number", 0)),
                str(r.get("effective_date") or ""),
                KEY_RANK[r["status"]],
            ),
        )
        winner = dict(ordered[-1])
        if len(ordered) > 1:
            previous = ordered[-2]
            if all(
                previous.get(f) == winner.get(f)
                for f in ("status", "revision_number", "effective_date")
            ) and set(previous.get("accepted_answers", [])) != set(
                winner.get("accepted_answers", [])
            ):
                raise ValueError("Conflicting key versions")
        winner["history_count"] = len(ordered)
        winner["was_revised"] = any(
            v.get("status") in ("revised", "multiple_accepted", "dropped")
            for v in ordered
        )
        winner["prior_statuses"] = [v.get("status") for v in ordered[:-1]]
        resolved[k] = winner
    return resolved


def score_response_with_key(
    selected_option: str | None,
    effective_key: dict[str, Any],
    *,
    correct_marks: int = 4,
    wrong_marks: int = -1,
    dropped_marks: int | None = None,
) -> dict[str, Any]:
    """Deterministic NTA-style scoring preserving dropped / multiple-accepted rules."""
    status = effective_key.get("status")
    if status in ("pending", "provisional") or status not in KEY_RANK:
        return {"outcome": "unverified", "marks": None, "counted": False}
    if status == "dropped":
        return {"outcome": "dropped", "marks": dropped_marks, "counted": False}
    if not selected_option:
        return {"outcome": "unattempted", "marks": 0, "counted": True}
    accepted = [str(x).upper() for x in effective_key.get("accepted_answers", [])]
    if selected_option.upper() in accepted:
        return {"outcome": "correct", "marks": correct_marks, "counted": True}
    return {"outcome": "incorrect", "marks": wrong_marks, "counted": True}


def deduplicate_historical_questions(
    questions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Link equivalent items across language variants / paper codes / reordered options
    so chapter frequency is never double-counted, while preserving every occurrence."""
    by_fp: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_family: dict[str, list[str]] = defaultdict(list)
    for q in questions:
        stem = normalize(q.get("stem") or "")
        opts = sorted(normalize(str(o)) for o in (q.get("options") or []))
        fp = (
            q.get("fingerprint") or digest(f"{q.get('concept_id')}|{stem}|{opts}")
            if stem
            else q.get("historical_question_id")
        )
        by_fp[str(fp)].append(q)
        fam = q.get("family_id") or str(fp)
        by_family[fam].append(str(q.get("historical_question_id")))

    unique = []
    cross_paper_dups = 0
    for fp, occurrences in by_fp.items():
        primary = dict(occurrences[0])
        primary["occurrence_count"] = len(occurrences)
        primary["linked_languages"] = sorted(
            {str(o.get("language", "unknown")) for o in occurrences}
        )
        primary["linked_paper_codes"] = sorted(
            {str(o.get("paper_code", "unknown")) for o in occurrences}
        )
        primary["linked_years"] = sorted(
            {int(o["year"]) for o in occurrences if "year" in o}
        )
        primary["dedup_fingerprint"] = fp
        primary["occurrences"] = occurrences
        unique.append(primary)
        if len(occurrences) > 1:
            cross_paper_dups += len(occurrences) - 1

    repeated_across_years = [
        u["historical_question_id"] for u in unique if len(u["linked_years"]) >= 2
    ]
    return {
        "total_occurrences": len(questions),
        "unique_questions": len(unique),
        "unique_families": len(by_family),
        "deduplicated_variants": cross_paper_dups,
        "repeated_across_years": repeated_across_years,
        "items": unique,
    }


def score_optional_section(
    responses, *, attempt_limit, correct_marks, wrong_marks, dropped_marks
):
    """A caller supplies verified session rules. Excess attempts require review."""
    if type(attempt_limit) is not int or attempt_limit < 0:
        raise ValueError("Invalid section limit")
    if sum(bool(selected) for selected, _ in responses) > attempt_limit:
        return {"status": "section_rule_required", "marks": None}
    outcomes = [
        score_response_with_key(
            selected,
            key,
            correct_marks=correct_marks,
            wrong_marks=wrong_marks,
            dropped_marks=dropped_marks,
        )
        for selected, key in responses
    ]
    marks = [o["marks"] for o in outcomes]
    return {
        "status": "ok" if all(m is not None for m in marks) else "unverified",
        "marks": sum(marks) if all(m is not None for m in marks) else None,
        "outcomes": outcomes,
    }


def estimate_difficulty(
    *,
    reasoning_steps: int = 1,
    concepts_involved: int = 1,
    calculation_complexity: int = 0,
    prerequisite_depth: int = 0,
    abstraction: int = 0,
) -> dict[str, Any]:
    """Transparent heuristic difficulty estimate (NEVER psychometric IRT calibration)."""
    score = (
        max(1, reasoning_steps)
        + max(0, concepts_involved - 1) * 1.2
        + max(0, calculation_complexity) * 0.8
        + max(0, prerequisite_depth) * 0.6
        + max(0, abstraction) * 0.7
    )
    if score < 2.5:
        band = "Easy"
    elif score < 4.5:
        band = "Medium"
    else:
        band = "Hard"
    return {
        "estimated_band": band,
        "heuristic_score": round(score, 2),
        "methodology": "additive_heuristic_v1",
        "empirically_calibrated": False,
    }


def backtest_concept_priority(
    records: list[dict[str, Any]],
    *,
    train_until_year: int,
    test_years: list[int],
    top_k: int = 10,
) -> dict[str, Any]:
    """Chronological backtest preventing future-data leakage vs uniform baseline.

    Returns status='insufficient_real_data' if no real/non-synthetic records match.
    """
    if not test_years or any(year <= train_until_year for year in test_years):
        raise ValueError("Holdout years must follow the training cutoff")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("top_k must be positive")
    origins = {r.get("data_origin", "unknown") for r in records}
    if origins and origins not in ({"synthetic"}, {"authorized_pyq"}):
        raise ValueError("Use a single explicit question-level origin")
    train = [
        r for r in records if int(r["year"]) <= train_until_year and r.get("concept_id")
    ]
    test = [
        r for r in records if int(r["year"]) in set(test_years) and r.get("concept_id")
    ]
    seen = {r.get("fingerprint") or r.get("family_id") for r in train} - {None}
    before = len(test)
    test = [r for r in test if (r.get("fingerprint") or r.get("family_id")) not in seen]
    if not train or not test:
        return {
            "status": "insufficient_data",
            "data_origin": sorted(origins) if origins else ["none"],
            "synthetic_warning": "synthetic" in origins,
            "train_count": len(train),
            "test_count": len(test),
            "message": "Acquire authorized historical question-level records across train and held-out years to run genuine backtesting.",
        }

    train_freq = Counter(r["concept_id"] for r in train)
    test_freq = Counter(r["concept_id"] for r in test)
    total_test = sum(test_freq.values())
    all_concepts = sorted(train_freq)
    ranked = sorted(train_freq, key=lambda cid: (-train_freq[cid], cid))[:top_k]
    hist_recall = sum(test_freq[c] for c in ranked) / max(1, total_test)
    # Uniform baseline: expected share captured by picking top_k out of len(all_concepts)
    # Uniform selection is drawn only from the training vocabulary.
    known_fraction = sum(test_freq[c] for c in train_freq) / max(1, total_test)
    uniform_recall = known_fraction * min(1.0, top_k / max(1, len(all_concepts)))
    is_syn = "synthetic" in origins
    return {
        "status": "ok",
        "data_origin": sorted(origins),
        "synthetic_warning": is_syn,
        "disclaimer": (
            "SYNTHETIC ENGINEERING VALIDATION — NOT real NEET predictive accuracy."
            if is_syn
            else "Descriptive chronological holdout evaluation only."
        ),
        "train_until_year": train_until_year,
        "test_years": sorted(test_years),
        "top_k": top_k,
        "train_questions": len(train),
        "test_questions": len(test),
        "excluded_overlapping_variants": before - len(test),
        "historical_priority_recall": round(hist_recall, 4),
        "uniform_baseline_recall": round(uniform_recall, 4),
        "delta_vs_uniform": round(hist_recall - uniform_recall, 4),
        "top_predicted_concepts": ranked,
    }
