"""One version per file. Never update a previous version or infer equivalence by name."""

import csv
import hashlib
import io
import json
import re
from collections import Counter

from django.core.exceptions import ValidationError
from django.db import transaction

from .graph import Graph
from .models import LEVELS, Concept, Dependency, SyllabusNode, SyllabusVersion

LIMIT = 4_000_000
VERSION = (
    "code exam year title organization url published checksum expected_units".split()
)
NODE = "code name description subject strand grade position citation resource".split()
EDGE = "kind priority rationale".split()


def parse(filename, data):
    if len(data) > LIMIT:
        raise ValidationError("Maximum 4 MB.")
    try:
        raw = data.decode("utf-8-sig")
        if filename.lower().endswith(".csv"):
            reader = csv.DictReader(io.StringIO(raw), strict=True)
            if not reader.fieldnames or len(set(reader.fieldnames)) != len(
                reader.fieldnames
            ):
                raise ValueError("Check column headers.")
            rows = [{k: v for k, v in r.items() if v != ""} for r in reader]
        elif filename.lower().endswith(".json"):

            def unique(pairs):
                if len(dict(pairs)) != len(pairs):
                    raise ValueError("Duplicate JSON field.")
                return dict(pairs)

            rows = json.loads(raw, object_pairs_hook=unique)
        else:
            raise ValueError("Choose JSON or CSV.")
        if not isinstance(rows, list) or not 2 <= len(rows) <= 16000:
            raise ValueError("Expected 2 to 16,000 rows.")
        for i, r in enumerate(rows, 1):
            if not isinstance(r, dict) or any(
                not k or type(v) not in (str, int) for k, v in r.items()
            ):
                raise ValueError(f"Row {i}: use named text or integer values.")
            r = {k: str(v).strip() for k, v in r.items()}
            if any(re.search(r"[\x00\ud800-\udfff]", value) for value in r.values()):
                raise ValueError(f"Row {i}: invalid Unicode or NUL.")
            rows[i - 1] = r
            t = r.get("type")
            allowed = (
                VERSION
                if i == 1
                else EDGE + ["source", "target"]
                if t == "Edge"
                else NODE + ["parent", "concept", "reuse"]
            )
            if (
                (i == 1 and t != "Version")
                or (i > 1 and t not in (*LEVELS, "Edge"))
                or set(r) - set(allowed) - {"type"}
            ):
                raise ValueError(
                    f"Row {i}: check type and columns. Review states cannot be imported."
                )
        return rows
    except (ValueError, csv.Error, RecursionError) as e:
        raise ValidationError(str(e)) from e


def fields(row, names):
    return {k: row[k] for k in names if row.get(k)}


def clean(obj, row, exclude=()):
    try:
        obj.full_clean(
            exclude=exclude, validate_unique=False, validate_constraints=False
        )
    except ValidationError as e:
        raise ValidationError(f"Row {row}: " + " ".join(e.messages)) from e


@transaction.atomic
def load(rows, actor, dry=False):
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    v = SyllabusVersion(**fields(rows[0], VERSION), digest=digest, imported_by=actor)
    clean(v, 1)
    if v.pk == "demo-v1":
        raise ValidationError("Reserved workspace identifier.")
    counts = dict(Counter(r["type"] for r in rows[1:]))
    old = SyllabusVersion.objects.filter(pk=v.pk).first()
    if old:
        if old.digest != digest:
            raise ValidationError(
                "Existing version differs. Choose a new version code."
            )
        return old, counts, "Already imported"
    grouped = {k: [] for k in (*LEVELS, "Edge")}
    ids = set()
    for i, r in enumerate(rows[1:], 2):
        t = r["type"]
        if t != "Edge":
            if not r.get("code") or r["code"] in ids:
                raise ValidationError(f"Row {i}: missing or duplicate node ID.")
            ids.add(r["code"])
            if t != "Concept" and ("concept" in r or "reuse" in r):
                raise ValidationError(f"Row {i}: unexpected concept reference.")
        grouped[t].append((i, r))
    if not grouped["Subject"]:
        raise ValidationError("Missing subject.")
    existing = Concept.objects.in_bulk(
        {r.get("concept", "") for _, r in grouped["Concept"]}
    )
    nodes = {}
    new = {}
    subjects = set()
    endpoints = set()
    # Bulk-create in levels so parents have real keys. Preview rolls back this transaction.
    v.save(force_insert=True)
    for t in LEVELS:
        batch = []
        for i, r in grouped[t]:
            p = nodes.get(r.get("parent"))
            if (r.get("parent") and not p) or (
                t == "Subject" and r.get("subject") in subjects
            ):
                raise ValidationError(
                    f"Row {i}: unresolved parent or duplicate subject."
                )
            if t == "Subject":
                subjects.add(r.get("subject"))
            n = SyllabusNode(version=v, parent=p, kind=t, **fields(r, NODE))
            if t == "Concept":
                key = r.get("concept")
                c = existing.get(key)
                if (
                    not key
                    or not p
                    or (c and r.get("reuse") != "yes")
                    or (not c and r.get("reuse"))
                ):
                    raise ValidationError(
                        f"Row {i}: specify a concept and explicitly confirm existing identity with reuse=yes."
                    )
                if not c:
                    c = new.setdefault(
                        key,
                        Concept(
                            code=key,
                            subject=n.subject,
                            name=n.name,
                            chapter=p.parent.name if p.parent_id else "",
                            version=v.pk,
                            task=n.description,
                        ),
                    )
                    clean(c, i)
                endpoints.add(key)
                n.concept = c
            clean(n, i, ["version", "parent", "concept"])
            nodes[n.code] = n
            batch.append(n)
        if t == "Concept":
            Concept.objects.bulk_create(new.values())
        SyllabusNode.objects.bulk_create(batch)
    pairs = set()
    edges = []
    for i, r in grouped["Edge"]:
        a, b = r.get("source"), r.get("target")
        k = (a, b, r.get("kind"))
        if a == b or not {a, b} <= endpoints or k in pairs:
            raise ValidationError(
                f"Row {i}: duplicate, missing or identical endpoints."
            )
        pairs.add(k)
        e = Dependency(version=v, source_id=a, target_id=b, **fields(r, EDGE))
        try:
            e.clean_fields(exclude=["source", "target", "version"])
        except ValidationError as err:
            raise ValidationError(f"Row {i}: " + " ".join(err.messages)) from err
        edges.append(e)
    Graph([(a, b) for a, b, t in pairs if t == "Required"], endpoints).order()
    Dependency.objects.bulk_create(edges)
    if dry:
        transaction.set_rollback(True)
    return v, counts, "Preview" if dry else "Imported draft"
