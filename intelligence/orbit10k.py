"""Private, versioned Orbit 10K preparation and bounded candidate rehearsal."""

import collections
import csv
import hashlib
import json
import os
import re
import sqlite3
from pathlib import Path
from time import monotonic

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import connection

from study import imports
from study.models import AcademicSource, Question
from study.validation import digest, normalize

from .academic_schema import build_pack, validate_record, verify_pack
from .numerical_10k import verify as verify_numerical
from .orbit10k_aliases import ALIASES
from .qi_screening import screen_candidate

VERSION = "orbit10k-map-3"
SOURCE = "orbit-10k-drafts"
BATCH_SIZE = 250
# Explicit candidate mappings for narrowly matching numerical objectives.
NUMERIC_MAP = {
    6: "p3-3",
    8: "p4-2",
    9: "p4-3",
    10: "p5-2",
    12: "p6-1",
    13: "p7-2",
    15: "p8-2",
    18: "p10-1",
    19: "p11-1",
    20: "p11-6",
    21: "p12-2",
    22: "p12-3",
    23: "p12-9",
    24: "p13-4",
    26: "p14-5",
    27: "p16-3",
    28: "p16-7",
    29: "p17-2",
    31: "c1-2",
    33: "c1-4",
    36: "c4-4",
    37: "c5-1",
    38: "c5-1",
    39: "c5-1",
    40: "c5-4",
    41: "c5-1",
    42: "c6-2",
    43: "c6-4",
    48: "c8-2",
    49: "c8-1",
}
# These pairs are related, but the objective is narrower/different.
NUMERIC_MEDIUM = {19, 24, 42}
# Group candidates only where the entire group has a narrow shared objective.
GROUP_MAP = {
    "orb10-b04": "b2-1",
    "orb10-b07": "b3-4",
    "orb10-b08": "b3-6",
    "orb10-b14": "b5-6",
    "orb10-b21": "b8-4",
    "orb10-c17": "c17-1",
}
GROUP_MEDIUM = {"orb10-b04", "orb10-b07", "orb10-b14", "orb10-b21", "orb10-c17"}
STOP = set(
    "a an the to of and for by from with in on is are be using apply explain identify compare determine calculate interpret distinguish infer recognise recognize reasoning value relationship find".split()
)


def tokens(text):
    # Conservative normalization, not a semantic equivalence claim.
    text = (
        normalize(text)
        .replace("organisation", "organization")
        .replace("fertilisation", "fertilization")
    )
    return {
        w.rstrip("s")
        for w in re.findall(r"[a-z]+[0-9]*", text)
        if w not in STOP and len(w) > 2
    }


def private_write(path, data):
    path = Path(path)
    if not path.parent.is_dir():
        path.parent.mkdir(parents=True, mode=0o700)
    if path.is_symlink():
        raise ValueError("Refuse symlink")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data)


def json_file(path, data):
    private_write(path, json.dumps(data, ensure_ascii=False, indent=2))


def csv_file(path, rows):
    import io

    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    private_write(path, stream.getvalue())


def snapshot_catalog(path):
    """The only personal database access in preparation is a read-only catalog."""
    with sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        db.row_factory = sqlite3.Row
        nodes = {
            r["id"]: dict(r)
            for r in db.execute(
                "select * from study_syllabusnode where version_id='nmc-2026-map2'"
            )
        }
        concepts = {
            r["code"]: dict(r) for r in db.execute("select * from study_concept")
        }
        catalog = []
        for n in nodes.values():
            if n["kind"] != "Concept" or not n["active"] or not n["concept_id"]:
                continue
            parent = nodes.get(n["parent_id"])
            chain = []
            while parent:
                chain.append(parent)
                parent = nodes.get(parent["parent_id"])
            unit = next((p for p in chain if p["kind"] == "Unit"), None)
            chapter = next((p for p in chain if p["kind"] == "Chapter"), None)
            topic = next((p for p in chain if p["kind"] == "Topic"), None)
            # Some imported unit codes use suffixes; concept placement codes are stable.
            prefix = re.match(r"^[pcb]\d+", n["code"], re.I)
            catalog.append(
                dict(
                    placement=n["code"],
                    concept=n["concept_id"],
                    subject=n["subject"],
                    grade=n["grade"],
                    strand=n["strand"],
                    name=n["name"],
                    description=n["description"],
                    unit=prefix.group().lower() if prefix else "",
                    unit_name=unit["name"] if unit else "",
                    chapter=chapter["name"] if chapter else "",
                    topic=topic["name"] if topic else "",
                    review=n["review"],
                    concept_record=concepts[n["concept_id"]],
                )
            )
        q = [
            dict(r)
            for r in db.execute(
                "select code,concept_id,family,fingerprint,shape,state,purpose,stem from study_question"
            )
        ]
        docs = collections.Counter(
            r[0]
            for r in db.execute(
                "select concept_id from intelligence_document where state='pending' and current=1"
            )
        )
        approved_docs = collections.Counter(
            r[0]
            for r in db.execute(
                "select concept_id from intelligence_document where state='approved' and current=1"
            )
        )
        edges = [
            dict(r)
            for r in db.execute(
                "select source_id,target_id,kind,review from study_dependency"
            )
        ]
        return dict(
            catalog=catalog,
            questions=q,
            docs=dict(docs),
            approved_docs=dict(approved_docs),
            edges=edges,
        )


def map_identifier(item, group, catalog):
    candidates = [
        n
        for n in catalog
        if n["subject"] == group["subject"] and n["unit"] == group["unit"].lower()
    ]
    external = item["id"]
    term = item.get("term") or group["topic"]
    association = item.get("association") or group.get("rule", "")
    result = dict(
        external_id=external,
        subject=group["subject"],
        unit=group["unit"],
        term=term,
        association=association,
        mapping_version=VERSION,
        review_required=True,
        classification="Unmapped",
        method="no sufficient same-unit evidence",
        proposed=[],
        evidence=[],
    )
    curated = None
    if external.startswith("orb10-n"):
        number = int(external[-2:])
        curated = NUMERIC_MAP.get(number)
        medium = number in NUMERIC_MEDIUM
    else:
        alias = ALIASES.get(external)
        if alias and alias[0] == term:
            curated, medium = alias[1:]
        else:
            medium = True
    if curated:
        node = next((n for n in candidates if n["placement"] == curated), None)
        if node:
            result.update(
                classification="Medium-confidence candidate"
                if medium
                else "High-confidence candidate",
                method="curated formula/group objective candidate",
                proposed=[node["concept"]],
                evidence=[node["name"]],
            )
            return result
    a = tokens(term)
    b = tokens(association)
    scored = []
    for n in candidates:
        words = tokens(n["name"] + " " + n["description"])
        hit = a & words
        support = b & words
        if not (hit or support):
            continue
        score = 3 * len(hit) + len(support)
        scored.append((score, n, sorted(hit | support), len(hit), len(support)))
    scored.sort(key=lambda x: (-x[0], x[1]["placement"]))
    if not scored:
        return result
    best = scored[0]
    tied = [x for x in scored if x[0] == best[0]]
    if len(tied) > 1:
        result.update(
            classification="Ambiguous",
            method="tied same-unit lexical matches",
            proposed=[x[1]["concept"] for x in tied],
            evidence=[x[1]["name"] for x in tied],
        )
    else:
        exact = normalize(term) == normalize(best[1]["name"])
        strong = best[3] >= 2 or (best[3] >= 1 and best[4] >= 2)
        result.update(
            classification="Exact candidate"
            if exact
            else "High-confidence candidate"
            if strong
            else "Medium-confidence candidate",
            method="same-unit subject lexical match",
            proposed=[best[1]["concept"]],
            evidence=[best[1]["name"], ", ".join(best[2])],
        )
    return result


def check_associations(row, notes):
    """Checks consistency against supplied associations; not independent science."""
    pairs = [notes.get(cid) for cid in row["concept_ids"]]
    if not all(pairs):
        return "unknown_association"
    selected = row["options"][row["correct_index_zero_based"]]
    kind = row["item_type"]
    try:
        if kind == "recall" and len(pairs) == 1:
            term, assoc = pairs[0]
            stem = row["question"].split("“", 1)[1].rsplit("”", 1)[0]
            return (
                "consistent"
                if (stem, selected) in ((assoc, term), (term, assoc))
                else "inconsistent"
            )
        if kind == "ordered_pair" and len(pairs) == 2:
            return (
                "consistent"
                if selected == " / ".join(p[1] for p in pairs)
                else "inconsistent"
            )
        if kind == "match" and len(pairs) == 3:
            lines = row["question"].splitlines()
            labels = [line[3:] for line in lines if re.match(r"[123]\. ", line)]
            expected = "–".join(str(labels.index(p[1]) + 1) for p in pairs)
            return "consistent" if expected == selected else "inconsistent"
        if kind == "mismatch":
            known = {term: assoc for term, assoc in pairs}
            wrong = []
            for option in row["options"]:
                term, assoc = option.split(" → ", 1)
                if term not in known:
                    return "unknown_association"
                if known[term] != assoc:
                    wrong.append(option)
            return "consistent" if wrong == [selected] else "inconsistent"
    except (ValueError, IndexError):
        return "inconsistent"
    return "unsupported_format"


def structural(row):
    required = (
        "code",
        "subject",
        "unit",
        "topic",
        "family_candidate",
        "question",
        "explanation",
        "options",
        "correct_index_zero_based",
        "concept_ids",
        "status",
        "student_visible",
        "item_type",
        "provenance",
    )
    return (
        all(k in row for k in required)
        and all(
            isinstance(row[k], str) and row[k].strip() and len(row[k]) <= 12000
            for k in required
            if k
            not in (
                "options",
                "correct_index_zero_based",
                "concept_ids",
                "student_visible",
            )
        )
        and row["subject"] in ("Physics", "Chemistry", "Biology")
        and row["status"] == "draft_unreviewed"
        and row["student_visible"] is False
        and isinstance(row["options"], list)
        and len(row["options"]) == 4
        and all(isinstance(o, str) and o.strip() for o in row["options"])
        and len({normalize(o) for o in row["options"]}) == 4
        and type(row["correct_index_zero_based"]) is int
        and 0 <= row["correct_index_zero_based"] < 4
        and isinstance(row["concept_ids"], list)
        and bool(row["concept_ids"])
        and all(isinstance(x, str) for x in row["concept_ids"])
        and row.get("purpose") == "Guided"
    )


def canonical(row, mapped):
    ids = list(dict.fromkeys(mapped))
    return validate_record(
        "question",
        dict(
            code=row["code"],
            family=row["family_candidate"],
            concept=ids[0],
            secondary="|".join(ids[1:]),
            reference=SOURCE,
            source="Orbit 10K original generated candidate; mapping v1; independent review required",
            purpose="Guided",
            difficulty="Unknown",
            language="English",
            topic=row["topic"],
            skill=row["item_type"],
            stem=row["question"],
            a=row["options"][0],
            b=row["options"][1],
            c=row["options"][2],
            d=row["options"][3],
            answer="ABCD"[row["correct_index_zero_based"]],
            explanation=row["explanation"],
            authoring="AI",
            review_state="pending_review",
        ),
    )


def prepare(stage, catalog_path, output):
    start = monotonic()
    stage = Path(stage)
    output = Path(output)
    checks = json.loads((stage / "checksums.json").read_text())
    for name, expected in checks.items():
        if (
            Path(name).name != name
            or hashlib.sha256((stage / name).read_bytes()).hexdigest() != expected
        ):
            raise ValueError("Archive checksum mismatch")
    snap = snapshot_catalog(catalog_path)
    catalog = snap["catalog"]
    groups = json.loads((stage / "concepts.json").read_text())["groups"]
    questions = json.loads((stage / "question_candidates.json").read_text())
    mappings = {}
    notes = {}
    knowledge = []
    for group in groups:
        items = group.get("notes") or [{"id": group["id"]}]
        for item in items:
            mapped = map_identifier(item, group, catalog)
            mappings[item["id"]] = mapped
            if "term" in item:
                notes[item["id"]] = (item["term"], item["association"])
            knowledge.append(
                dict(
                    external_id=item["id"],
                    subject=group["subject"],
                    unit=group["unit"],
                    topic=group["topic"],
                    term=item.get("term"),
                    association=item.get("association"),
                    formula=group.get("rule"),
                    example_template=group.get("example"),
                    mapping=mapped,
                    review_state="pending_review",
                    limitations="Generated short association or formula template; independent scientific review and full explanation required",
                )
            )
    existing_fp = {q["fingerprint"] for q in snap["questions"]}
    existing_shape = {q["shape"] for q in snap["questions"]}
    existing_code = {q["code"] for q in snap["questions"]}
    seen_fp = set()
    seen_code = set()
    seen_shape = set()
    seen_stem = set()
    results = []
    importable = []
    clusters = collections.Counter()
    numerical = collections.Counter()
    association = collections.Counter()
    option_pos = collections.Counter()
    subject = collections.Counter()
    warned = collections.Counter()
    mapped_by_concept = collections.defaultdict(set)
    families_by_concept = collections.defaultdict(set)
    importable_by_concept = collections.defaultdict(set)
    subject_status = collections.Counter()
    unit_grades = collections.defaultdict(set)
    for n in catalog:
        unit_grades[(n["subject"], n["unit"])].add(n["grade"])
    all_grades = collections.Counter()
    bank_tokens = collections.defaultdict(list)
    for q in snap["questions"]:
        if not q["code"].startswith("p5e-gap-"):
            bank_tokens[q["concept_id"]].append((q["code"], tokens(q["stem"])))
    grades = collections.Counter()
    eligible_classes = {"Exact candidate", "High-confidence candidate"}
    lookup = {n["concept"]: n for n in catalog}
    for row in questions:
        out = dict(
            code=row.get("code"),
            subject=row.get("subject"),
            family=row.get("family_candidate"),
            item_type=row.get("item_type"),
            status="Rejected",
            structural_valid=False,
            warnings=[],
            mapping_ids=[],
            numerical=None,
        )
        if not structural(row):
            out["warnings"] = ["invalid_structure"]
            results.append(out)
            continue
        out["structural_valid"] = True
        stem = normalize(row["question"])
        fp = digest(json.dumps([stem, sorted(normalize(o) for o in row["options"])]))
        shape = digest(re.sub(r"\d+(?:\.\d+)?", "#", stem))
        out.update(
            fingerprint=fp,
            shape=shape,
            exact_duplicate=fp in existing_fp or fp in seen_fp,
            code_collision=row["code"] in existing_code or row["code"] in seen_code,
            near_shape=shape in seen_shape or shape in existing_shape,
            stem_collision=stem in seen_stem,
            existing_overlap=fp in existing_fp or shape in existing_shape,
        )
        seen_fp.add(fp)
        seen_code.add(row["code"])
        seen_shape.add(shape)
        seen_stem.add(stem)
        clusters[
            (
                row["family_candidate"],
                row["item_type"],
                tuple(sorted(row["concept_ids"])),
            )
        ] += 1
        option_pos[row["correct_index_zero_based"]] += 1
        subject[row["subject"]] += 1
        grade_values = unit_grades[(row["subject"], row["unit"].lower())]
        all_grades[
            next(iter(grade_values)) if len(grade_values) == 1 else "11/12 or uncertain"
        ] += 1
        findings = screen_candidate(
            {
                "stem": row["question"],
                "explanation": row["explanation"],
                "subject": row["subject"],
                "options": row["options"],
                "key": row["correct_index_zero_based"],
            }
        )[1]
        out["warnings"] = [f["code"] for f in findings]
        if row["item_type"] == "calculation":
            num = verify_numerical(row)
            out["numerical"] = num
            numerical[num["status"]] += 1
            consistency = num["status"] == "independently_verified"
        else:
            chk = check_associations(row, notes)
            out["association_check"] = chk
            association[chk] += 1
            consistency = chk == "consistent"
        mapped = [mappings.get(i) for i in row["concept_ids"]]
        ids = list(
            dict.fromkeys(
                cid
                for m in mapped
                if m and m["classification"] in eligible_classes
                for cid in m["proposed"]
            )
        )
        fully_mapped = all(
            m and m["classification"] in eligible_classes and len(m["proposed"]) == 1
            for m in mapped
        )
        out["mapping_ids"] = ids
        words = tokens(row["question"])
        near_bank = set()
        for cid in ids:
            for code, other in bank_tokens[cid]:
                if (
                    len(words & other) >= 4
                    and len(words & other) / max(1, len(words | other)) >= 0.8
                ):
                    near_bank.add(code)
        out["lexical_bank_near_matches"] = sorted(near_bank)
        if near_bank:
            out["warnings"].append("bank_lexical_review")
        out["mapping_classifications"] = [
            m["classification"] if m else "Unmapped" for m in mapped
        ]
        for cid in ids:
            mapped_by_concept[cid].add(row["code"])
            families_by_concept[cid].add(row["family_candidate"])
        if fully_mapped:
            grades[lookup[ids[0]]["grade"]] += 1
        if out["exact_duplicate"] or out["code_collision"]:
            out["status"] = "Rejected"
            out["warnings"].append("duplicate")
        elif not consistency or any(
            f["severity"] == "Error" and f["code"] != "bio_missing_evidence"
            for f in findings
        ):
            out["status"] = "Requires correction"
        elif any(f["code"] == "bio_missing_evidence" for f in findings):
            out["status"] = "Quarantined"
            out["warnings"].append("independent_source_evidence_required")
        elif not fully_mapped:
            out["status"] = "Quarantined"
            out["warnings"].append("mapping_review_required")
        else:
            try:
                can = canonical(row, ids)
                out["status"] = "Eligible with warnings"
                out["warnings"].extend(
                    ["specialist_review_required", "generated_family_variants"]
                )
                importable.append(can)
                for cid in ids:
                    importable_by_concept[cid].add(row["code"])
            except (ValueError, KeyError, ValidationError) as exc:
                out["status"] = "Requires correction"
                out["warnings"].append(type(exc).__name__)
        warned.update(out["warnings"])
        subject_status[(row["subject"], out["status"])] += 1
        results.append(out)
    formula_count = collections.Counter()
    misconception_count = collections.Counter()
    for filename, counter in (
        ("formulas-complete.json", formula_count),
        ("misconceptions-complete.json", misconception_count),
    ):
        path = stage.parent / "json-packs" / filename
        if path.exists():
            counter.update(
                r["concept_id"] for r in verify_pack(json.loads(path.read_text()))
            )
    definitions = collections.Counter()
    templates = collections.Counter()
    for item in knowledge:
        if item["mapping"]["classification"] in eligible_classes:
            (definitions if item["term"] else templates).update(
                item["mapping"]["proposed"]
            )
    coverage = []
    for n in catalog:
        cid = n["concept"]
        bank = [
            q
            for q in snap["questions"]
            if q["concept_id"] == cid and not q["code"].startswith("p5e-gap-")
        ]
        coverage.append(
            dict(
                placement=n["placement"],
                concept=cid,
                subject=n["subject"],
                grade=n["grade"],
                unit=n["unit"],
                chapter=n["chapter"],
                topic=n["topic"],
                objective=n["name"],
                pending_documents=snap["docs"].get(cid, 0),
                approved_documents=snap["approved_docs"].get(cid, 0),
                authored_pending=sum(q["state"] == "Pending" for q in bank),
                placeholder_count=sum(
                    q["concept_id"] == cid and q["code"].startswith("p5e-gap-")
                    for q in snap["questions"]
                ),
                approved_questions=sum(q["state"] == "Approved" for q in bank),
                mapped_candidates=len(mapped_by_concept[cid]),
                mapped_families=len(families_by_concept[cid]),
                rehearse_eligible_candidates=len(importable_by_concept[cid]),
                existing_formula_drafts=formula_count[cid],
                existing_misconception_drafts=misconception_count[cid],
                mapped_association_drafts=definitions[cid],
                mapped_numerical_templates=templates[cid],
                existing_families=len(
                    {q["family"] for q in bank if q["state"] == "Pending"}
                ),
                historical_questions=0,
                prerequisite_candidates=sum(
                    e["target_id"] == cid for e in snap["edges"]
                ),
                needs_theory_review=True,
                needs_independent_review=True,
            )
        )
    summary = dict(
        version=VERSION,
        records=len(questions),
        structural_valid=sum(r["structural_valid"] for r in results),
        status=dict(collections.Counter(r["status"] for r in results)),
        mapping=dict(
            collections.Counter(m["classification"] for m in mappings.values())
        ),
        identifiers=len(mappings),
        numerical=dict(numerical),
        association=dict(association),
        subjects=dict(subject),
        subject_status={f"{s}|{k}": n for (s, k), n in subject_status.items()},
        unit_grade_counts=dict(all_grades),
        mapped_primary_grades=dict(grades),
        source_families=len({r["family_candidate"] for r in questions}),
        similarity_clusters=len(clusters),
        cluster_variants=sum(v - 1 for v in clusters.values()),
        exact_duplicates=sum(r.get("exact_duplicate", False) for r in results),
        near_shape_variants=sum(r.get("near_shape", False) for r in results),
        existing_overlap=sum(r.get("existing_overlap", False) for r in results),
        existing_lexical_near=sum(
            bool(r.get("lexical_bank_near_matches")) for r in results
        ),
        code_collisions=sum(r.get("code_collision", False) for r in results),
        answer_positions=dict(option_pos),
        warning_counts=dict(warned),
        importable=len(importable),
        objectives=len(coverage),
        objectives_with_high_mapping=sum(r["mapped_candidates"] > 0 for r in coverage),
        objectives_with_eligible_questions=sum(
            r["rehearse_eligible_candidates"] > 0 for r in coverage
        ),
        seconds=round(monotonic() - start, 3),
    )
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    json_file(output / "summary.json", summary)
    json_file(output / "catalog.json", catalog)
    json_file(output / "mapping.json", list(mappings.values()))
    csv_file(
        output / "mapping.csv",
        [
            {
                **m,
                "proposed": "|".join(m["proposed"]),
                "evidence": "|".join(m["evidence"]),
            }
            for m in mappings.values()
        ],
    )
    json_file(output / "screening.json", results)
    csv_file(
        output / "screening.csv",
        [
            {
                k: (
                    json.dumps(r.get(k), ensure_ascii=False)
                    if isinstance(r.get(k), (list, dict))
                    else r.get(k)
                )
                for k in (
                    "code",
                    "subject",
                    "family",
                    "item_type",
                    "status",
                    "structural_valid",
                    "mapping_ids",
                    "mapping_classifications",
                    "numerical",
                    "association_check",
                    "warnings",
                    "exact_duplicate",
                    "near_shape",
                    "existing_overlap",
                )
            }
            for r in results
        ],
    )
    json_file(output / "knowledge_candidates.json", knowledge)
    csv_file(output / "coverage.csv", coverage)
    json_file(
        output / "question_pack.json",
        build_pack(
            "question",
            "orbit10k-screened-v1",
            importable,
            meta={
                "mapping": VERSION,
                "origin": "generated_draft",
                "review": "pending only",
            },
        ),
    )
    return summary


def ensure_rehearsal_target():
    """Independent guard before any source or candidate write."""
    if settings.ORBIT_ENV != "test":
        raise ValueError("Use an explicitly isolated test target")
    if connection.vendor == "postgresql":
        from study.postgres_checks import local_only

        local_only()
    elif connection.vendor == "sqlite":
        name = str(connection.settings_dict["NAME"])
        approved_copy = settings.BASE_DIR / ".audit/phase5e1/rehearsal.sqlite3"
        private_copy = (
            approved_copy.resolve() == approved_copy
            and approved_copy.is_file()
            and not approved_copy.is_symlink()
            and Path(name).absolute() == approved_copy
        )
        if not (
            name == ":memory:"
            or re.fullmatch(
                r"file:memorydb_[A-Za-z0-9_]+\?mode=memory&cache=shared", name
            )
            or private_copy
        ):
            raise ValueError("Refuse persistent SQLite target")
    else:
        raise ValueError("Unsupported rehearsal target")


def import_pack(pack, actor="isolated-rehearsal"):
    """Use the normal pending-only importer. Each deterministic batch is atomic."""
    ensure_rehearsal_target()
    records = verify_pack(pack)
    if pack["record_type"] != "question":
        raise ValueError("Expected question pack")
    source = AcademicSource.objects.get(pk=SOURCE)
    if (
        source.verified
        or source.category != "AI candidate"
        or not (source.can_import and source.can_store)
    ):
        raise ValueError("Expected unverified candidate source")
    for r in records:
        if (
            r.get("review_state") != "pending_review"
            or r["purpose"] != "Guided"
            or r["reference"] != SOURCE
        ):
            raise ValueError("Only guided pending review candidates")
    start = monotonic()
    ids = []
    for i in range(0, len(records), BATCH_SIZE):
        rows = [
            {k: v for k, v in r.items() if k != "review_state"}
            for r in records[i : i + BATCH_SIZE]
        ]
        raw = json.dumps(
            rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
        batch = imports.commit("orbit10k.json", raw, actor)
        ids.append(batch.pk)
    qs = Question.objects.filter(batch_id__in=ids)
    if qs.exclude(state="Pending", purpose="Guided", demo=False).exists():
        raise ValueError("Unexpected publication")
    return dict(
        batches=len(ids),
        rows=qs.count(),
        families=qs.values("family").distinct().count(),
        seconds=round(monotonic() - start, 3),
        backend=connection.vendor,
    )
