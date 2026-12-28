"""Fail-closed bulk validator and dry-run importer for authorized 2016–2026 NEET UG PYQs.

Strict policy:
- Refuses EVERY record lacking explicit rights_verified=True, non-empty source_code,
  and non-empty permission_ref.
- Dry-run is the default; DB writes are refused unless BOTH apply=True AND an
  already-verified matching AcademicSource exists AND rights_confirmed=True.
- Never fabricates papers, answer keys, revised keys, or academic approvals.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from django.db import transaction

from study.models import AcademicSource, Concept, ImportBatch, Question

from .question_predictor import classify_question_type

VALID_YEARS = range(2005, 2027)  # AIPMT/NEET UG 2005..2026 inclusive
VALID_LANGUAGES = frozenset({"English", "Hindi", "Hinglish"})
KEY_LETTERS = {"A": 0, "B": 1, "C": 2, "D": 3, "1": 0, "2": 1, "3": 2, "4": 3}


def _truthy_strict(val: Any) -> bool:
    if val is True:
        return True
    if isinstance(val, str) and val.strip().lower() == "true":
        return True
    return False


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().casefold())


def pyq_fingerprint(rec: dict[str, Any]) -> str:
    opts = sorted(_normalize_text(str(o)) for o in rec.get("options", []))
    raw = json.dumps(
        {
            "year": rec.get("year"),
            "session": _normalize_text(str(rec.get("session", ""))),
            "stem": _normalize_text(str(rec.get("stem", ""))),
            "options": opts,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_key_index(val: Any) -> int | None:
    if val is None or val == "":
        return None
    if isinstance(val, int) and not isinstance(val, bool) and 0 <= val <= 3:
        return val
    s = str(val).strip().upper()
    if s in KEY_LETTERS:
        return KEY_LETTERS[s]
    if s in ("0",):
        return 0
    return None


def _parse_options(raw_opts: Any) -> list[str]:
    if isinstance(raw_opts, list):
        return [str(o).strip() for o in raw_opts]
    if isinstance(raw_opts, str):
        txt = raw_opts.strip()
        if txt.startswith("["):
            try:
                loaded = json.loads(txt)
                if isinstance(loaded, list):
                    return [str(o).strip() for o in loaded]
            except ValueError:
                pass
        if "||" in txt:
            return [p.strip() for p in txt.split("||")]
    return []


def load_pyq_records(file_path: Path) -> list[dict[str, Any]]:
    """Load PYQ rows from JSON (list or {'records': [...]}) or CSV."""
    if not file_path.is_file():
        raise FileNotFoundError(f"PYQ input file not found: {file_path}")
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [dict(r) for r in data]
        if isinstance(data, dict) and isinstance(data.get("records"), list):
            return [dict(r) for r in data["records"]]
        raise ValueError("JSON PYQ file must be a list or contain a 'records' list.")
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as fh:
            return [dict(r) for r in csv.DictReader(fh)]
    raise ValueError(f"Unsupported PYQ file format: {suffix} (expected .json or .csv)")


def validate_pyq_record(rec: dict[str, Any], *, index: int) -> dict[str, Any]:
    """Validate one PYQ record with strict fail-closed rights & key resolution."""
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Fail-closed rights gate (highest priority)
    rights_verified = _truthy_strict(rec.get("rights_verified"))
    source_code = str(rec.get("source_code") or "").strip()
    permission_ref = str(rec.get("permission_ref") or "").strip()
    if not rights_verified:
        errors.append("rights_verified_required")
    if not source_code:
        errors.append("missing_source_code")
    if not permission_ref:
        errors.append("missing_permission_ref")

    # 2. Exam identity & metadata
    try:
        year = int(rec.get("year"))
    except (TypeError, ValueError):
        year = -1
    if year not in VALID_YEARS:
        errors.append("invalid_year_outside_2005_2026")

    session = str(rec.get("session") or "").strip()
    paper_code = str(rec.get("paper_code") or "").strip()
    language = str(rec.get("language") or "English").strip()
    if not session:
        errors.append("missing_session")
    if not paper_code:
        errors.append("missing_paper_code")
    if language not in VALID_LANGUAGES:
        errors.append("invalid_language")

    try:
        qno = int(rec.get("question_no"))
    except (TypeError, ValueError):
        qno = -1
    max_qno = 240 if year in VALID_YEARS and year <= 2012 else 200
    if not (1 <= qno <= max_qno):
        errors.append("invalid_question_no")

    # 3. Stem and 4 distinct options
    stem = str(rec.get("stem") or "").strip()
    options = _parse_options(rec.get("options"))
    if not stem:
        errors.append("missing_stem")
    if len(options) != 4 or any(not o for o in options):
        errors.append("requires_exactly_4_nonempty_options")
    elif len({_normalize_text(o) for o in options}) != 4:
        errors.append("duplicate_options")

    # 4. Official / revised / dropped / multi-answer key resolution
    dropped = _truthy_strict(rec.get("dropped"))
    raw_multi = rec.get("multi_answer_keys") or []
    if isinstance(raw_multi, str):
        raw_multi = [p.strip() for p in raw_multi.split(",") if p.strip()]
    multi_keys = [k for k in (_parse_key_index(x) for x in raw_multi) if k is not None]
    official_key = _parse_key_index(rec.get("official_key"))
    revised_key = _parse_key_index(rec.get("revised_key"))

    resolved_key: int | None = None
    key_status = "unresolved"
    if dropped:
        key_status = "dropped_bonus"
        warnings.append("official_dropped_question")
    elif multi_keys:
        resolved_key = multi_keys[0]
        key_status = "multi_answer"
        warnings.append(
            f"multi_answer_keys:{','.join(str(k) for k in sorted(set(multi_keys)))}"
        )
    elif revised_key is not None:
        resolved_key = revised_key
        key_status = "revised_key_applied"
        if official_key is not None and official_key != revised_key:
            warnings.append(f"key_changed:{official_key}->{revised_key}")
    elif official_key is not None:
        resolved_key = official_key
        key_status = "official_key"
    else:
        errors.append("missing_official_or_revised_key")

    qtype = classify_question_type(
        stem,
        skill=str(rec.get("skill") or ""),
        diagram=str(rec.get("diagram") or ""),
        metadata=rec,
    )
    concept_id = str(rec.get("concept_id") or "").strip() or None
    fp = pyq_fingerprint({**rec, "options": options})

    return {
        "index": index,
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "fingerprint": fp,
        "year": year if year in VALID_YEARS else None,
        "exam_family": str(
            rec.get("exam_family")
            or ("AIPMT" if year in VALID_YEARS and year <= 2012 else "NEET UG")
        ),
        "session": session,
        "paper_code": paper_code,
        "language": language,
        "question_no": qno if 1 <= qno <= max_qno else None,
        "source_code": source_code,
        "permission_ref": permission_ref,
        "rights_verified": rights_verified,
        "concept_id": concept_id,
        "question_type": qtype["question_type"],
        "stem": stem,
        "options": options,
        "official_key": official_key,
        "revised_key": revised_key,
        "resolved_key": resolved_key,
        "multi_answer_keys": sorted(set(multi_keys)),
        "dropped": dropped,
        "key_status": key_status,
        "explanation": str(rec.get("explanation") or "").strip(),
        "formula_ids": list(rec.get("formula_ids") or [])
        if isinstance(rec.get("formula_ids"), list)
        else [],
    }


def process_pyq_batch(
    records: list[dict[str, Any]],
    *,
    apply: bool = False,
    rights_confirmed: bool = False,
    operator: str = "cli",
) -> dict[str, Any]:
    """Validate (and only when explicitly authorized + rights-verified, import as Pending).

    Fail-closed: ANY rights failure blocks the entire apply step.
    """
    validated = [validate_pyq_record(r, index=i) for i, r in enumerate(records)]
    seen_fps: set[str] = set()
    duplicates = 0
    for item in validated:
        if item["fingerprint"] in seen_fps:
            item["valid"] = False
            item["errors"].append("duplicate_in_batch")
            duplicates += 1
        seen_fps.add(item["fingerprint"])

    accepted = [v for v in validated if v["valid"]]
    rejected = [v for v in validated if not v["valid"]]
    rights_blocked = sum(
        1
        for v in rejected
        if any(
            e in v["errors"]
            for e in (
                "rights_verified_required",
                "missing_source_code",
                "missing_permission_ref",
            )
        )
    )
    type_summary: dict[str, int] = {}
    year_summary: dict[int, int] = {}
    for v in accepted:
        type_summary[v["question_type"]] = type_summary.get(v["question_type"], 0) + 1
        if v["year"] is not None:
            year_summary[v["year"]] = year_summary.get(v["year"], 0) + 1

    report: dict[str, Any] = {
        "mode": "apply" if apply else "dry_run",
        "total_records": len(records),
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "rights_blocked_count": rights_blocked,
        "duplicates_in_batch": duplicates,
        "by_question_type": type_summary,
        "by_year": year_summary,
        "imported_count": 0,
        "rejected_sample": [
            {"index": r["index"], "errors": r["errors"]} for r in rejected[:15]
        ],
    }

    if not apply:
        return report

    if not rights_confirmed:
        raise PermissionError(
            "Refusing to write PYQs without explicit rights confirmation flag."
        )
    if rejected:
        raise PermissionError(
            f"Fail-closed: {len(rejected)} record(s) failed validation/rights checks ({rights_blocked} rights-blocked)."
        )
    if not accepted:
        return report

    # Verify every referenced AcademicSource exists and is verified & permitted
    src_codes = sorted({v["source_code"] for v in accepted})
    sources = {s.code: s for s in AcademicSource.objects.filter(code__in=src_codes)}
    for code in src_codes:
        src = sources.get(code)
        if not src or not (src.verified and src.can_import and src.can_store):
            raise PermissionError(
                f"AcademicSource '{code}' is missing or not verified with can_import & can_store."
            )

    concept_ids = {v["concept_id"] for v in accepted if v["concept_id"]}
    concepts = {c.code: c for c in Concept.objects.filter(code__in=concept_ids)}
    missing_concepts = sorted(concept_ids - set(concepts))
    if missing_concepts:
        raise ValueError(f"Unknown concept_id(s): {', '.join(missing_concepts[:10])}")

    batch_digest = hashlib.sha256(
        json.dumps([v["fingerprint"] for v in accepted], sort_keys=True).encode("utf-8")
    ).hexdigest()

    imported = 0
    with transaction.atomic():
        batch, created = ImportBatch.objects.get_or_create(
            digest=batch_digest,
            defaults={
                "operator": operator[:150],
                "count": len(accepted),
                "report": [
                    {"year": y, "count": c} for y, c in sorted(year_summary.items())
                ],
            },
        )
        if not created:
            report["already_imported"] = True
            return report
        for v in accepted:
            if v["dropped"] or v["resolved_key"] is None:
                continue
            code = f"pyq-{v['year']}-{re.sub(r'[^a-z0-9]+', '-', v['paper_code'].lower()).strip('-')}-q{v['question_no']}"
            if Question.objects.filter(fingerprint=v["fingerprint"]).exists():
                continue
            Question.objects.create(
                code=code[:50],
                family=code[:50],
                version=1,
                purpose="Practice",
                state="Pending",  # Always Pending until independent academic review!
                demo=False,
                authoring="Transcribed",
                source=f"{v['source_code']} ({v['year']} {v['session']} {v['paper_code']})"[
                    :160
                ],
                reference=sources[v["source_code"]],
                syllabus="pyq-authorized",
                concept=concepts.get(v["concept_id"]) if v["concept_id"] else None,
                stem=v["stem"],
                options=v["options"],
                key=v["resolved_key"],
                explanation=v["explanation"]
                or f"Official/revised key status: {v['key_status']}",
                skill=v["question_type"],
                language=v["language"],
                notes=f"permission_ref={v['permission_ref']}; key_status={v['key_status']}; warnings={','.join(v['warnings'])}",
                batch=batch,
            )
            imported += 1

    report["imported_count"] = imported
    report["batch_digest"] = batch_digest
    return report
