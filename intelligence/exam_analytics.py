"""Deterministic Python historical examination pattern analytics.

CRITICAL: Always preserves data_origin so synthetic engineering fixtures can NEVER be
presented as actual NEET historical trends. Never claims exact future paper prediction.
"""

from collections import Counter, defaultdict
from itertools import combinations
from typing import Any

from .academic_schema import validate_record
from .historical_pipeline import resolve_effective_answer_keys


def analyse_exam_patterns(
    exam_records: list[dict[str, Any]],
    key_records: list[dict[str, Any]],
    *,
    syllabus_changes: dict[str, str] | None = None,
    subject_filter: str | None = None,
) -> dict[str, Any]:
    """Compute deterministic historical frequency & structure analytics over authorized records."""
    exams = {r["exam_id"]: validate_record("historical_exam", r) for r in exam_records}
    if len(exams) != len(exam_records):
        raise ValueError("Duplicate exam identifier")
    keys = list(
        resolve_effective_answer_keys(
            [validate_record("answer_key", r) for r in key_records]
        ).values()
    )

    origins = {e["data_origin"] for e in exams.values()} | {
        k["data_origin"] for k in keys
    }
    if not origins:
        return {
            "status": "no_data",
            "data_origin": "none",
            "synthetic_warning": False,
            "total_exams": 0,
            "total_questions": 0,
            "limitations": [
                "No authorized historical NEET/AIPMT records are currently ingested."
            ],
        }

    is_synthetic = "synthetic" in origins
    if is_synthetic and origins != {"synthetic"}:
        raise ValueError("Separate synthetic and academic datasets")
    chapter_freq: Counter[str] = Counter()
    concept_freq: Counter[str] = Counter()
    type_dist: Counter[str] = Counter()
    diff_dist: Counter[str] = Counter()
    status_dist: Counter[str] = Counter()
    year_counts: dict[int, Counter[str]] = defaultdict(Counter)
    exam_structure: dict[int, int] = {}
    concept_years: dict[str, set[int]] = defaultdict(set)
    combo_freq: Counter[tuple[str, str]] = Counter()
    exam_concepts: dict[str, list[str]] = defaultdict(list)

    matched = 0
    occurrences = set()
    for k in keys:
        exam = exams.get(k["exam_id"])
        if (
            not exam
            or "cancel" in str(exam.get("lifecycle_status", "")).lower()
            or k["status"] in ("pending", "provisional")
        ):
            continue
        if not is_synthetic and (
            exam["data_origin"] != "authorized_pyq"
            or k["data_origin"] != "authorized_pyq"
            or exam["rights_status"] != "authorized"
        ):
            continue
        if not is_synthetic:
            # An authoritative canonical identifier must link known booklet/language
            # variants before occurrence counts can be computed.
            if not k.get("historical_question_id"):
                continue
            occurrence = (exam["year"], exam["session"], k["historical_question_id"])
            if occurrence in occurrences:
                continue
            occurrences.add(occurrence)
        if subject_filter and k.get("subject") != subject_filter:
            continue
        matched += 1
        yr = exam["year"]
        cid = k.get("concept_id") or "unmapped"
        subj = k.get("subject") or "Unknown"
        status_dist[k["status"]] += 1
        concept_freq[cid] += 1
        concept_years[cid].add(yr)
        chapter_freq[cid.split("-")[0] if "-" in cid else cid] += 1
        type_dist[k.get("question_type") or "Unspecified"] += 1
        diff_dist[k.get("difficulty_estimate") or "Unknown"] += 1
        year_counts[yr][subj] += 1
        exam_structure[yr] = exam_structure.get(yr, 0) + 1
        if cid != "unmapped":
            exam_concepts[k["exam_id"]].append(cid)

    for cids in exam_concepts.values():
        unique = sorted(set(cids))
        for a, b in combinations(unique, 2):
            combo_freq[(a, b)] += 1

    repeated_concepts = sorted(
        (
            {"concept_id": cid, "years_seen": sorted(yrs), "total": concept_freq[cid]}
            for cid, yrs in concept_years.items()
            if cid != "unmapped" and len(yrs) >= 2
        ),
        key=lambda row: (-len(row["years_seen"]), -row["total"], row["concept_id"]),
    )

    return {
        "status": "ok",
        "data_origin": "synthetic" if is_synthetic else sorted(origins)[0],
        "origins_present": sorted(origins),
        "synthetic_warning": is_synthetic,
        "disclaimer": (
            "SYNTHETIC ENGINEERING FIXTURE — NOT actual NEET exam trends."
            if is_synthetic
            else "Descriptive historical counts only; does not predict future papers."
        ),
        "total_exams": len(exams),
        "total_questions": matched,
        "scored_questions": matched - status_dist["dropped"],
        "years_covered": sorted(year_counts.keys()),
        "exam_structure_by_year": dict(sorted(exam_structure.items())),
        "subject_by_year": {str(y): dict(c) for y, c in sorted(year_counts.items())},
        "chapter_prefix_frequency": dict(chapter_freq.most_common()),
        "concept_frequency": dict(concept_freq.most_common()),
        "question_type_distribution": dict(type_dist.most_common()),
        "difficulty_distribution": dict(diff_dist.most_common()),
        "answer_key_status_distribution": dict(status_dist.most_common()),
        "repeated_concept_patterns": repeated_concepts,
        "top_concept_pairs": [
            {"pair": list(pair), "count": cnt}
            for pair, cnt in combo_freq.most_common(10)
        ],
        "syllabus_version_changes": syllabus_changes or {},
        "limitations": [
            "Descriptive statistics only — never guarantees future NEET weightage.",
            "Dropped/revised keys are preserved separately from valid scored items.",
        ],
    }


def analyse_exam_metadata(exam_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize verified factual exam-structure changes (2005-2026) WITHOUT fabricating
    question-level frequency stats."""
    exams = [validate_record("historical_exam", r) for r in exam_records]
    if len({e["exam_id"] for e in exams}) != len(exams):
        raise ValueError("Duplicate exam identifier")
    if not exams:
        return {"status": "no_data", "sessions": 0, "years_covered": []}
    years = sorted({e["year"] for e in exams})
    by_year: dict[int, list[str]] = defaultdict(list)
    q_counts: dict[int, list[int]] = defaultdict(list)
    for e in exams:
        by_year[e["year"]].append(e["session"])
        if e.get("question_count") is not None:
            q_counts[e["year"]].append(int(e["question_count"]))
    return {
        "status": "metadata_only",
        "sessions": len(exams),
        "years_covered": years,
        "year_range": f"{years[0]}–{years[-1]}",
        "sessions_by_year": {str(y): s for y, s in sorted(by_year.items())},
        "question_counts_by_year": {str(y): c for y, c in sorted(q_counts.items())},
        "acquired_question_records": 0,
        "disclaimer": "Verified structural metadata only — question-level frequency analytics require authorized paper & key acquisition.",
    }
