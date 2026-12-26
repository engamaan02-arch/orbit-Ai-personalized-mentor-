"""Bounded, all-or-nothing candidate imports. No publishing privileges."""

import csv
import io
import json
import re
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import AcademicSource, Concept, ImportBatch, Question
from .validation import digest, identify

LIMIT = 1_000_000
ROWS = 1000
REQUIRED = "code family concept reference source purpose difficulty language stem a b c d answer explanation".split()
OPTIONAL = "topic secondary prerequisites skill kind seconds short notation diagram reserved shuffle_safe authoring".split()
COLUMNS = REQUIRED + OPTIONAL


def unique_keys(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate JSON field.")
    return result


def parse(name, raw):
    if not raw or len(raw) > LIMIT:
        raise ValueError("Use a non-empty UTF-8 file up to 1 MB.")
    text = raw.decode("utf-8-sig")
    if "\0" in text:
        raise ValueError("NUL characters are not supported.")
    suffix = Path(name).suffix.lower()
    if suffix == ".json":
        try:
            rows = json.loads(text, object_pairs_hook=unique_keys)
        except RecursionError as e:
            raise ValueError("JSON nesting too deep.") from e
    elif suffix == ".csv":
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(
            reader.fieldnames
        ):
            raise ValueError("Missing or repeated headers.")
        rows = []
        for row in reader:
            rows.append(row)
            if len(rows) > ROWS:
                raise ValueError("Maximum 1000 rows.")
    else:
        raise ValueError("Choose CSV or JSON.")
    if not isinstance(rows, list) or not 1 <= len(rows) <= ROWS:
        raise ValueError("Expected 1–1000 rows.")
    return rows


def candidate(row, concepts, sources):
    if not isinstance(row, dict) or set(row) - set(COLUMNS):
        raise ValueError(
            "Unexpected columns. Use the template. Review fields are forbidden."
        )
    if any(
        type(x) is not str
        and not (k == "seconds" and type(x) is int)
        and not (k in ("reserved", "shuffle_safe") and type(x) is bool)
        for k, x in row.items()
    ):
        raise ValueError("Use flat text or integer fields.")
    data = {k: str(v).strip() for k, v in row.items()}
    if any("\x00" in x or re.search(r"[\ud800-\udfff]", x) for x in data.values()):
        raise ValueError("Invalid Unicode or NUL character.")
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        raise ValueError("Missing " + ", ".join(missing))
    concept = data.pop("concept")
    extras = {}
    for field in ("secondary", "prerequisites"):
        tags = [v.strip() for v in data.pop(field, "").split("|") if v.strip()]
        if (
            concept not in concepts
            or not set(tags) <= concepts
            or concept in tags
            or len(tags) != len(set(tags))
        ):
            raise ValueError("Unknown or repeated concept.")
        extras[field] = tags
    source = sources.get(data.pop("reference"))
    if not source or not source.can_import or not source.can_store:
        raise ValueError("Source missing or import/storage permission unavailable.")
    answer = data.pop("answer").upper()
    if answer not in list("ABCD"):
        raise ValueError("Answer must be A, B, C or D.")
    options = [data.pop(k) for k in "abcd"]
    for k in ("reserved", "shuffle_safe"):
        value = data.pop(k, "").lower()
        if value not in ("", "true", "false"):
            raise ValueError(f"{k} must be true or false.")
        data[k] = value == "true"
    for k in ("seconds", "authoring", "skill", "kind", "notation"):
        if not data.get(k):
            data.pop(k, None)
    demo = source.category == "Demo" or data.get("authoring") == "Demo"
    if source.category == "AI candidate":
        data["authoring"] = "AI"
    q = Question(
        **data,
        reference=source,
        syllabus=source.syllabus,
        concept_id=concept,
        options=options,
        key="ABCD".index(answer),
        state="Pending",
        demo=demo,
    )
    identify(q)
    q.full_clean(
        exclude=["concept", "reference"],
        validate_unique=False,
        validate_constraints=False,
    )
    return q, extras


def preview(name, raw):
    rows = parse(name, raw)
    concepts = set(Concept.objects.values_list("pk", flat=True))
    sources = AcademicSource.objects.in_bulk()
    report = []
    candidates = []

    def message(n, level, text):
        report.append({"row": n, "level": level, "message": text})

    for i, row in enumerate(rows, 1):
        try:
            q, extras = candidate(row, concepts, sources)
            candidates.append((i, q, extras))
        except (ValidationError, ValueError) as e:
            message(
                i,
                "Error",
                " ".join(e.messages) if isinstance(e, ValidationError) else str(e),
            )
    seen = {}
    for field in ("code", "fingerprint", "shape", "family"):
        values = {getattr(q, field) for _, q, _ in candidates}
        seen[field] = set(
            Question.objects.filter(**{field + "__in": values}).values_list(
                field, flat=True
            )
        )
    for i, q, _ in candidates:
        for field, level, text in [
            ("code", "Error", "Identifier already exists."),
            ("fingerprint", "Error", "Exact duplicate content."),
            ("shape", "Warning", "Similar or numerical variant. Review family."),
            ("family", "Warning", "Existing family. Check independence."),
        ]:
            value = getattr(q, field)
            if value in seen[field]:
                message(i, level, text)
            seen[field].add(value)
        if not q.reference.verified:
            message(i, "Warning", "Unverified source. Publishing blocked.")
        message(i, "Info", f"{q.code} · {q.purpose} · {q.stem[:100]}")
    return candidates, report


def signature(name, raw):
    return digest(Path(name).suffix.lower() + ":" + raw.hex())


@transaction.atomic
def commit(name, raw, operator):
    key = signature(name, raw)
    previous = ImportBatch.objects.filter(digest=key).first()
    if previous:
        return previous
    candidates, report = preview(name, raw)
    if any(r["level"] == "Error" for r in report):
        raise ValidationError("Import blocked. Preview the file again.")
    batch = ImportBatch.objects.create(
        digest=key, operator=operator, count=len(candidates), report=report
    )
    for _, q, _ in candidates:
        q.batch = batch
    Question.objects.bulk_create([q for _, q, _ in candidates], batch_size=100)
    for field in ("secondary", "prerequisites"):
        through = getattr(Question, field).through
        through.objects.bulk_create(
            [
                through(question_id=q.pk, concept_id=c)
                for _, q, extras in candidates
                for c in extras[field]
            ]
        )
    return batch
