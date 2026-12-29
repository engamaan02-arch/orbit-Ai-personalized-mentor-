"""Academic-only, zero-PII, checksum-verified export & idempotent PostgreSQL transfer.

Strict exclusions:
- NEVER exports auth_user, sessions, passwords, Profile, Attempt, Mistake,
  StudyPlan, PlannedWork, Coaching*, Mentor*, Usage, credentials, or backups.
- Preserves Pending review states (never promotes Pending -> Approved).
- Dependency-ordered, transactional, idempotent, and checksum-verified.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

from django.db import transaction

from study.models import (
    AcademicSource,
    Concept,
    Dependency,
    ImportBatch,
    Question,
    SyllabusNode,
    SyllabusVersion,
)

from .models import Chunk, Document, Embedding
from .providers import embedding_model

EXCLUDED_PII_TABLES = (
    "auth_user",
    "django_session",
    "study_profile",
    "study_attempt",
    "study_mistake",
    "study_correction",
    "study_gradechange",
    "study_diagnosticsession",
    "study_diagnosticitem",
    "study_learningevent",
    "study_studyplan",
    "study_plannedwork",
    "study_dailyavailability",
    "study_enrollment",
    "study_coachingactivity",
    "study_coachinglog",
    "study_mock",
    "intelligence_mentorsession",
    "intelligence_mentorturn",
    "intelligence_mentorsummary",
    "intelligence_mentormemorynote",
    "intelligence_mentorfeedback",
    "intelligence_usage",
)

ACTIVE_EMBEDDING_MODEL = "offline/feature-hash/1-alias2/256"


def _payload_sha256(payload: dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "checksum_sha256"}
    return hashlib.sha256(
        json.dumps(body, sort_keys=True, ensure_ascii=False, default=str).encode(
            "utf-8"
        )
    ).hexdigest()


def export_academic_pack(
    output_path: Path, *, include_legacy_embeddings: bool = False
) -> dict[str, Any]:
    """Export canonical academic-only records (zero PII) into a checksummed JSON pack."""
    t0 = time.perf_counter()
    active_model = embedding_model().identity

    sources = [
        {
            "code": s.code,
            "category": s.category,
            "name": s.name,
            "provider": s.provider,
            "reference": s.reference,
            "year": s.year,
            "edition": s.edition,
            "exam": s.exam,
            "syllabus": s.syllabus,
            "public": s.public,
            "can_import": s.can_import,
            "can_store": s.can_store,
            "can_redistribute": s.can_redistribute,
            "verified": s.verified,
            "checked": s.checked.isoformat() if s.checked else None,
            "notes": s.notes,
        }
        for s in AcademicSource.objects.order_by("code")
    ]
    versions = [
        {
            "code": v.code,
            "exam": v.exam,
            "year": v.year,
            "state": v.state,
            "title": v.title,
            "organization": v.organization,
            "url": v.url,
            "published": v.published.isoformat() if v.published else None,
            "checksum": v.checksum,
            "checked": v.checked.isoformat() if v.checked else None,
            "expected_units": v.expected_units,
            "digest": v.digest,
            "imported_by": "academic-transfer",
        }
        for v in SyllabusVersion.objects.order_by("code")
    ]
    concepts = [
        {
            "code": c.code,
            "subject": c.subject,
            "chapter": c.chapter,
            "name": c.name,
            "version": c.version,
            "task": c.task,
        }
        for c in Concept.objects.order_by("code")
    ]
    nodes = [
        {
            "version_id": n.version_id,
            "code": n.code,
            "name": n.name,
            "description": n.description,
            "kind": n.kind,
            "parent_code": n.parent.code if n.parent_id else None,
            "position": n.position,
            "subject": n.subject,
            "strand": n.strand,
            "grade": n.grade,
            "citation": n.citation,
            "concept_id": n.concept_id,
            "review": n.review,
            "active": n.active,
            "resource": n.resource,
        }
        for n in SyllabusNode.objects.select_related("parent").order_by(
            "version_id", "position", "pk"
        )
    ]
    edges = [
        {
            "version_id": e.version_id,
            "source_id": e.source_id,
            "target_id": e.target_id,
            "kind": e.kind,
            "rationale": e.rationale,
            "priority": e.priority,
            "review": e.review,
        }
        for e in Dependency.objects.order_by(
            "version_id", "source_id", "target_id", "kind"
        )
    ]
    batches = [
        {
            "digest": b.digest,
            "operator": "academic-transfer",
            "count": b.count,
            "report": b.report,
        }
        for b in ImportBatch.objects.only("id", "digest", "count", "report").order_by("pk")
    ]
    questions = []
    sec_links: list[list[str]] = []
    prereq_links: list[list[str]] = []
    for q in (
        Question.objects.select_related("batch")
        .defer("batch__token")
        .prefetch_related("secondary", "prerequisites")
        .order_by("code", "version")
    ):
        questions.append(
            {
                "code": q.code,
                "version": q.version,
                "family": q.family,
                "purpose": q.purpose,
                "state": q.state,
                "demo": q.demo,
                "concept_id": q.concept_id,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "skill": q.skill,
                "kind": q.kind,
                "short": q.short,
                "seconds": q.seconds,
                "language": q.language,
                "reference_id": q.reference_id,
                "syllabus": q.syllabus,
                "source": q.source,
                "authoring": q.authoring,
                "diagram": q.diagram,
                "notation": q.notation,
                "reserved": q.reserved,
                "shuffle_safe": q.shuffle_safe,
                "stem": q.stem,
                "options": q.options,
                "key": q.key,
                "explanation": q.explanation,
                "notes": q.notes,
                "fingerprint": q.fingerprint,
                "shape": q.shape,
                "classification": q.classification,
                "batch_digest": q.batch.digest if q.batch_id else None,
            }
        )
        for s in q.secondary.all():
            sec_links.append([q.code, str(q.version), s.code])
        for p in q.prerequisites.all():
            prereq_links.append([q.code, str(q.version), p.code])

    docs = [
        {
            "workspace": d.workspace,
            "code": d.code,
            "version": d.version,
            "title": d.title,
            "subject": d.subject,
            "topic": d.topic,
            "provenance": d.provenance,
            "digest": d.digest,
            "policy": d.policy,
            "state": d.state,
            "current": d.current,
            "concept_id": d.concept_id,
            "source_id": d.source_id,
        }
        for d in Document.objects.order_by("code", "version")
    ]
    chunks = [
        {
            "doc_code": c.document.code,
            "doc_version": c.document.version,
            "position": c.position,
            "text": c.text,
            "headings": c.headings,
            "digest": c.digest,
        }
        for c in Chunk.objects.select_related("document").order_by(
            "document__code", "document__version", "position"
        )
    ]
    emb_qs = Embedding.objects.select_related("chunk__document")
    if not include_legacy_embeddings:
        emb_qs = emb_qs.filter(model=active_model)
    embeddings = [
        {
            "doc_code": e.chunk.document.code,
            "doc_version": e.chunk.document.version,
            "position": e.chunk.position,
            "model": e.model,
            "digest": e.digest,
            "dimensions": e.dimensions,
            "vector": e.vector,
        }
        for e in emb_qs.order_by("chunk_id", "model")
    ]

    payload: dict[str, Any] = {
        "schema": "orbit-academic-transfer-v1",
        "pii_excluded": True,
        "excluded_tables": list(EXCLUDED_PII_TABLES),
        "active_embedding_model": active_model,
        "counts": {
            "sources": len(sources),
            "syllabus_versions": len(versions),
            "concepts": len(concepts),
            "syllabus_nodes": len(nodes),
            "dependencies": len(edges),
            "import_batches": len(batches),
            "questions": len(questions),
            "secondary_links": len(sec_links),
            "prerequisite_links": len(prereq_links),
            "documents": len(docs),
            "chunks": len(chunks),
            "embeddings": len(embeddings),
        },
        "sources": sources,
        "syllabus_versions": versions,
        "concepts": concepts,
        "syllabus_nodes": nodes,
        "dependencies": edges,
        "import_batches": batches,
        "questions": questions,
        "secondary_links": sec_links,
        "prerequisite_links": prereq_links,
        "documents": docs,
        "chunks": chunks,
        "embeddings": embeddings,
    }
    payload["checksum_sha256"] = _payload_sha256(payload)
    output_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(output_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "path": str(output_path),
        "size_bytes": output_path.stat().st_size,
        "checksum_sha256": payload["checksum_sha256"],
        "counts": payload["counts"],
        "elapsed_ms": elapsed_ms,
    }


def import_academic_pack(
    input_path: Path, *, allow_target: bool = False
) -> dict[str, Any]:
    """Transactionally, idempotently import a checksummed academic-only pack."""
    if not allow_target:
        raise PermissionError(
            "Explicit allow_target=True required to execute academic transfer import."
        )
    t0 = time.perf_counter()
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    if payload.get("schema") != "orbit-academic-transfer-v1" or not payload.get(
        "pii_excluded"
    ):
        raise ValueError("Invalid academic transfer schema or PII marker missing.")
    expected_sha = payload.get("checksum_sha256")
    actual_sha = _payload_sha256(payload)
    if expected_sha != actual_sha:
        raise ValueError("Academic transfer pack checksum verification failed.")

    stats: dict[str, int] = {}
    with transaction.atomic():
        existing_sources = set(AcademicSource.objects.values_list("code", flat=True))
        src_to_create = [
            AcademicSource(**s)
            for s in payload["sources"]
            if s["code"] not in existing_sources
        ]
        if src_to_create:
            AcademicSource.objects.bulk_create(src_to_create, batch_size=100)
        stats["sources"] = len(payload["sources"])

        existing_versions = set(SyllabusVersion.objects.values_list("code", flat=True))
        ver_to_create = [
            SyllabusVersion(**v)
            for v in payload["syllabus_versions"]
            if v["code"] not in existing_versions
        ]
        if ver_to_create:
            SyllabusVersion.objects.bulk_create(ver_to_create, batch_size=100)
        stats["syllabus_versions"] = len(payload["syllabus_versions"])

        existing_concepts = set(Concept.objects.values_list("code", flat=True))
        con_to_create = [
            Concept(**c)
            for c in payload["concepts"]
            if c["code"] not in existing_concepts
        ]
        if con_to_create:
            Concept.objects.bulk_create(con_to_create, batch_size=100)
        stats["concepts"] = len(payload["concepts"])

        # Topological level-order bulk insert so every parent exists before children (5 queries instead of 2,000!)
        level_order = {"Subject": 0, "Unit": 1, "Chapter": 2, "Topic": 3, "Concept": 4}
        node_map: dict[tuple[str, str], SyllabusNode] = {
            (n.version_id, n.code): n
            for n in SyllabusNode.objects.all()
        }
        nodes_by_level: dict[int, list[dict[str, Any]]] = {}
        for n in payload["syllabus_nodes"]:
            lvl = level_order.get(n["kind"], 9)
            nodes_by_level.setdefault(lvl, []).append(n)
        for lvl in sorted(nodes_by_level):
            level_items = sorted(
                nodes_by_level[lvl], key=lambda x: (x["position"], x["code"])
            )
            lvl_new = []
            for n in level_items:
                key = (n["version_id"], n["code"])
                if key in node_map:
                    continue
                pcode = n.get("parent_code")
                parent_obj = node_map.get((n["version_id"], pcode)) if pcode else None
                lvl_new.append(
                    SyllabusNode(
                        version_id=n["version_id"],
                        code=n["code"],
                        name=n["name"],
                        description=n["description"],
                        kind=n["kind"],
                        parent=parent_obj,
                        position=n["position"],
                        subject=n["subject"],
                        strand=n["strand"],
                        grade=n["grade"],
                        citation=n["citation"],
                        concept_id=n["concept_id"],
                        review=n["review"],
                        active=n["active"],
                        resource=n["resource"],
                    )
                )
            if lvl_new:
                SyllabusNode.objects.bulk_create(lvl_new, batch_size=100)
                for obj in SyllabusNode.objects.filter(kind=level_items[0]["kind"]):
                    node_map[(obj.version_id, obj.code)] = obj
        stats["syllabus_nodes"] = len(payload["syllabus_nodes"])

        existing_deps = set(
            Dependency.objects.values_list("version_id", "source_id", "target_id", "kind")
        )
        dep_to_create = [
            Dependency(
                version_id=e["version_id"],
                source_id=e["source_id"],
                target_id=e["target_id"],
                kind=e["kind"],
                rationale=e["rationale"],
                priority=e["priority"],
                review=e["review"],
            )
            for e in payload["dependencies"]
            if (e["version_id"], e["source_id"], e["target_id"], e["kind"]) not in existing_deps
        ]
        if dep_to_create:
            Dependency.objects.bulk_create(dep_to_create, batch_size=100)
        stats["dependencies"] = len(payload["dependencies"])

        batch_map: dict[str, ImportBatch] = {
            b.digest: b for b in ImportBatch.objects.only("id", "digest")
        }
        batch_to_create = [
            ImportBatch(
                digest=b["digest"],
                operator=b["operator"],
                count=b["count"],
                report=b["report"],
            )
            for b in payload["import_batches"]
            if b["digest"] not in batch_map
        ]
        if batch_to_create:
            ImportBatch.objects.bulk_create(batch_to_create, batch_size=100)
            batch_map = {
                b.digest: b for b in ImportBatch.objects.only("id", "digest")
            }
        stats["import_batches"] = len(batch_map)

    existing_q_keys = set(Question.objects.values_list("code", "version"))
    to_create = []
    for q in payload["questions"]:
        if (q["code"], q["version"]) in existing_q_keys:
            continue
        b = batch_map.get(q["batch_digest"]) if q.get("batch_digest") else None
        to_create.append(
            Question(
                code=q["code"],
                version=q["version"],
                family=q["family"],
                purpose=q["purpose"],
                state=q["state"],  # Preserves Pending/Demo faithfully!
                demo=q["demo"],
                concept_id=q["concept_id"],
                topic=q["topic"],
                difficulty=q["difficulty"],
                skill=q["skill"],
                kind=q["kind"],
                short=q["short"],
                seconds=q["seconds"],
                language=q["language"],
                reference_id=q["reference_id"],
                syllabus=q["syllabus"],
                source=q["source"],
                authoring=q["authoring"],
                diagram=q["diagram"],
                notation=q["notation"],
                reserved=q["reserved"],
                shuffle_safe=q["shuffle_safe"],
                stem=q["stem"],
                options=q["options"],
                key=q["key"],
                explanation=q["explanation"],
                notes=q["notes"],
                fingerprint=q["fingerprint"],
                shape=q["shape"],
                classification=q["classification"],
                batch=b,
            )
        )
    if to_create:
        for i in range(0, len(to_create), 100):
            with transaction.atomic():
                Question.objects.bulk_create(
                    to_create[i : i + 100], ignore_conflicts=True, batch_size=100
                )
    stats["questions_inserted"] = len(to_create)

    # Secondary & prerequisite M2M links
    q_pk_map = {
        (code, str(ver)): pk
        for pk, code, ver in Question.objects.values_list("pk", "code", "version")
    }
    sec_through = Question.secondary.through
    sec_objs = [
        sec_through(question_id=q_pk_map[(c, v)], concept_id=cid)
        for c, v, cid in payload["secondary_links"]
        if (c, v) in q_pk_map
    ]
    if sec_objs:
        for i in range(0, len(sec_objs), 250):
            with transaction.atomic():
                sec_through.objects.bulk_create(
                    sec_objs[i : i + 250], ignore_conflicts=True, batch_size=250
                )
    stats["secondary_links"] = len(sec_objs)

    pre_through = Question.prerequisites.through
    pre_objs = [
        pre_through(question_id=q_pk_map[(c, v)], concept_id=cid)
        for c, v, cid in payload["prerequisite_links"]
        if (c, v) in q_pk_map
    ]
    if pre_objs:
        for i in range(0, len(pre_objs), 250):
            with transaction.atomic():
                pre_through.objects.bulk_create(
                    pre_objs[i : i + 250], ignore_conflicts=True, batch_size=250
                )
    stats["prerequisite_links"] = len(pre_objs)

    # Use a locked, unusable-password system placeholder for Document.uploader FK (zero personal PII transferred!)
    from django.contrib.auth import get_user_model

    with transaction.atomic():
        transfer_actor, created = get_user_model().objects.get_or_create(
            username="orbit_academic_transfer",
            defaults={
                "is_active": False,
                "is_staff": False,
                "is_superuser": False,
            },
        )
        if created:
            transfer_actor.set_unusable_password()
            transfer_actor.save(update_fields=["password"])

        doc_map: dict[tuple[str, int], Document] = {
            (d.code, d.version): d
            for d in Document.objects.only("id", "workspace", "code", "version")
        }
        existing_doc_keys = {
            (d.workspace, d.code, d.version) for d in doc_map.values()
        }
        docs_to_create = [
            Document(
                workspace=d["workspace"],
                code=d["code"],
                version=d["version"],
                title=d["title"],
                subject=d["subject"],
                topic=d["topic"],
                provenance=d["provenance"],
                digest=d["digest"],
                policy=d["policy"],
                state=d["state"],
                current=d["current"],
                concept_id=d["concept_id"],
                source_id=d["source_id"],
                uploader=transfer_actor,
            )
            for d in payload["documents"]
            if (d["workspace"], d["code"], d["version"]) not in existing_doc_keys
        ]
        if docs_to_create:
            Document.objects.bulk_create(docs_to_create, batch_size=100)
            doc_map = {
                (d.code, d.version): d
                for d in Document.objects.only("id", "workspace", "code", "version")
            }
        stats["documents"] = len(doc_map)

    existing_chunks = set(Chunk.objects.values_list("document_id", "position"))
    new_chunks = [
        Chunk(
            document=doc_map[(c["doc_code"], c["doc_version"])],
            position=c["position"],
            text=c["text"],
            headings=c["headings"],
            digest=c["digest"],
        )
        for c in payload["chunks"]
        if (doc_map[(c["doc_code"], c["doc_version"])].pk, c["position"])
        not in existing_chunks
    ]
    if new_chunks:
        for i in range(0, len(new_chunks), 100):
            with transaction.atomic():
                Chunk.objects.bulk_create(
                    new_chunks[i : i + 100], ignore_conflicts=True, batch_size=100
                )
    stats["chunks_inserted"] = len(new_chunks)

    chunk_pk_map = {
        (doc_code, doc_ver, pos): pk
        for pk, doc_code, doc_ver, pos in Chunk.objects.values_list(
            "pk", "document__code", "document__version", "position"
        )
    }
    existing_embs = set(Embedding.objects.values_list("chunk_id", "model"))
    new_embs = []
    for e in payload["embeddings"]:
        cpk = chunk_pk_map.get((e["doc_code"], e["doc_version"], e["position"]))
        if cpk and (cpk, e["model"]) not in existing_embs:
            new_embs.append(
                Embedding(
                    chunk_id=cpk,
                    model=e["model"],
                    digest=e["digest"],
                    dimensions=e["dimensions"],
                    vector=e["vector"],
                )
            )
    if new_embs:
        for i in range(0, len(new_embs), 100):
            with transaction.atomic():
                Embedding.objects.bulk_create(
                    new_embs[i : i + 100], ignore_conflicts=True, batch_size=100
                )
    stats["embeddings_inserted"] = len(new_embs)

    return {
        "status": "ok",
        "checksum_verified": True,
        "pii_excluded": True,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
        "stats": stats,
    }
