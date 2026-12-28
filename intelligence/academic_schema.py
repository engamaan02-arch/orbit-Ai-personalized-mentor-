"""Canonical versioned JSON interchange schemas (v1.0) for Orbit academic content.

JSON is the portable acquisition & interchange format; Django models (SQLite/PostgreSQL)
remain the canonical operational storage. Never creates a competing academic database.
"""

import hashlib
import json
import re
from typing import Any

SCHEMA_VERSION = "1.0"
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,95}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

ALLOWED_SUBJECTS = frozenset({"Physics", "Chemistry", "Biology"})
ALLOWED_REVIEW_STATES = frozenset(
    {"draft", "pending_review", "needs_revision", "rejected", "approved", "demo"}
)
ALLOWED_ORIGIN_TYPES = frozenset(
    {
        "original",
        "official_reference",
        "open_license_ref",
        "synthetic",
        "authorized_pyq",
    }
)

RECORD_SCHEMAS: dict[str, dict[str, tuple[str, ...]]] = {
    "syllabus": {
        "required": ("id", "exam", "year", "title", "organization", "url", "state"),
        "optional": ("published", "checksum", "expected_units", "notes"),
    },
    "concept": {
        "required": (
            "concept_id",
            "subject",
            "syllabus_version",
            "unit_code",
            "name",
            "learning_objective",
            "review_state",
        ),
        "optional": (
            "grade",
            "strand",
            "chapter_code",
            "topic_code",
            "definitions",
            "explanation",
            "keywords",
            "hinglish_synonyms",
            "formulas",
            "units_dimensions",
            "conditions_assumptions",
            "worked_examples",
            "misconceptions",
            "prerequisites",
            "related_concepts",
            "question_families",
            "historical_question_ids",
            "source_refs",
            "origin_version",
        ),
    },
    "lesson": {
        "required": (
            "code",
            "concept_id",
            "subject",
            "title",
            "language",
            "body_markdown",
            "source_code",
            "review_state",
        ),
        "optional": (
            "topic",
            "syllabus_version",
            "sha256",
            "chunk_count",
            "tags",
            "notes",
        ),
    },
    "formula": {
        "required": ("id", "concept_id", "subject", "name", "expression", "variables"),
        "optional": (
            "units",
            "dimensions",
            "conditions",
            "example",
            "source_refs",
            "review_state",
        ),
    },
    "misconception": {
        "required": ("id", "concept_id", "subject", "statement", "correction"),
        "optional": ("trigger_cue", "severity", "source_refs", "review_state"),
    },
    "question": {
        "required": (
            "code",
            "family",
            "concept",
            "purpose",
            "stem",
            "a",
            "b",
            "c",
            "d",
            "answer",
            "explanation",
            "reference",
        ),
        "optional": (
            "source",
            "difficulty",
            "language",
            "topic",
            "secondary",
            "prerequisites",
            "skill",
            "kind",
            "seconds",
            "short",
            "notation",
            "diagram",
            "reserved",
            "shuffle_safe",
            "authoring",
            "review_state",
        ),
    },
    "historical_exam": {
        "required": (
            "exam_id",
            "exam",
            "year",
            "session",
            "paper_code",
            "language",
            "rights_status",
            "data_origin",
        ),
        "optional": (
            "source_url",
            "question_count",
            "official_date",
            "notes",
            "lifecycle_status",
        ),
    },
    "answer_key": {
        "required": (
            "key_id",
            "exam_id",
            "question_number",
            "status",
            "accepted_answers",
            "data_origin",
        ),
        "optional": (
            "revision_number",
            "concept_id",
            "subject",
            "question_type",
            "difficulty_estimate",
            "source_url",
            "effective_date",
            "paper_code",
            "language",
            "historical_question_id",
            "notes",
        ),
    },
    "concept_relation": {
        "required": (
            "source_concept",
            "target_concept",
            "kind",
            "syllabus_version",
            "review_state",
        ),
        "optional": ("priority", "rationale", "source_refs"),
    },
    "academic_source": {
        "required": (
            "code",
            "category",
            "name",
            "provider",
            "reference",
            "can_import",
            "can_store",
            "can_redistribute",
            "verified",
        ),
        "optional": (
            "year",
            "edition",
            "exam",
            "syllabus",
            "license",
            "ai_rag_allowed",
            "checked",
            "notes",
        ),
    },
    "historical_pattern_stats": {
        "required": (
            "stats_id",
            "data_origin",
            "years_covered",
            "syllabus_version",
            "metrics",
        ),
        "optional": ("generated_at", "limitations", "source_exam_ids"),
    },
}


class SchemaValidationError(ValueError):
    """Raised when a portable academic JSON record violates schema v1.0."""


def canonical_checksum(payload: Any) -> str:
    encoded = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_record(record_type: str, record: dict[str, Any]) -> dict[str, Any]:
    """Validate one record against RECORD_SCHEMAS[record_type]."""
    if record_type not in RECORD_SCHEMAS:
        raise SchemaValidationError(f"Unknown record_type: {record_type}")
    if not isinstance(record, dict):
        raise SchemaValidationError(f"{record_type}: record must be a JSON object")

    spec = RECORD_SCHEMAS[record_type]
    required = set(spec["required"])
    allowed = required | set(spec["optional"])

    missing = sorted(required - set(record.keys()))
    if missing:
        raise SchemaValidationError(f"{record_type}: missing required fields {missing}")
    unknown = sorted(set(record.keys()) - allowed)
    if unknown:
        raise SchemaValidationError(f"{record_type}: unexpected fields {unknown}")

    for field in ("subject",):
        if field in record and record[field] not in ALLOWED_SUBJECTS:
            raise SchemaValidationError(
                f"{record_type}: invalid subject {record[field]!r}"
            )

    if "review_state" in record and record["review_state"] not in ALLOWED_REVIEW_STATES:
        raise SchemaValidationError(
            f"{record_type}: invalid review_state {record['review_state']!r}"
        )

    if "data_origin" in record and record["data_origin"] not in ALLOWED_ORIGIN_TYPES:
        raise SchemaValidationError(
            f"{record_type}: invalid data_origin {record['data_origin']!r}"
        )

    if record_type == "question":
        if record["answer"] not in ("A", "B", "C", "D"):
            raise SchemaValidationError("question: answer must be A, B, C, or D")
        if not SLUG_RE.match(str(record["family"])):
            raise SchemaValidationError(
                f"question: invalid family slug {record['family']!r}"
            )
        opts = [str(record[k]).strip() for k in ("a", "b", "c", "d")]
        if any(not o for o in opts) or len({o.casefold() for o in opts}) != 4:
            raise SchemaValidationError(
                "question: requires 4 distinct non-empty options"
            )

    if record_type == "historical_exam":
        year = record["year"]
        if type(year) is not int or not (1988 <= year <= 2100):
            raise SchemaValidationError(f"historical_exam: invalid year {year!r}")

    if record_type == "answer_key":
        if record["status"] not in (
            "official",
            "revised",
            "dropped",
            "multiple_accepted",
            "pending",
            "provisional",
        ):
            raise SchemaValidationError(
                f"answer_key: invalid status {record['status']!r}"
            )
        if not isinstance(record["accepted_answers"], list):
            raise SchemaValidationError("answer_key: accepted_answers must be a list")

    if record_type == "concept_relation":
        if record["source_concept"] == record["target_concept"]:
            raise SchemaValidationError("concept_relation: self-edge not allowed")

    if (
        "sha256" in record
        and record["sha256"]
        and not SHA256_RE.match(record["sha256"])
    ):
        raise SchemaValidationError(f"{record_type}: invalid sha256 checksum")

    return record


def build_pack(
    record_type: str,
    pack_id: str,
    records: list[dict[str, Any]],
    *,
    meta: dict | None = None,
) -> dict[str, Any]:
    """Wrap validated records in a versioned, checksummed portable JSON envelope."""
    validated = [validate_record(record_type, r) for r in records]
    checksum = canonical_checksum(validated)
    return {
        "schema_version": SCHEMA_VERSION,
        "record_type": record_type,
        "pack_id": pack_id,
        "count": len(validated),
        "checksum_sha256": checksum,
        "meta": meta or {},
        "records": validated,
    }


def verify_pack(pack: dict[str, Any]) -> list[dict[str, Any]]:
    """Verify envelope version, integrity checksum, and every contained record."""
    if not isinstance(pack, dict):
        raise SchemaValidationError("Pack must be a JSON object")
    if pack.get("schema_version") != SCHEMA_VERSION:
        raise SchemaValidationError(
            f"Unsupported schema_version: {pack.get('schema_version')!r}"
        )
    rtype = pack.get("record_type")
    records = pack.get("records")
    if not isinstance(records, list):
        raise SchemaValidationError("records must be a list")
    if pack.get("count") != len(records):
        raise SchemaValidationError("count mismatch")
    if canonical_checksum(records) != pack.get("checksum_sha256"):
        raise SchemaValidationError(
            "checksum_sha256 mismatch — pack altered or corrupted"
        )
    return [validate_record(rtype, r) for r in records]
