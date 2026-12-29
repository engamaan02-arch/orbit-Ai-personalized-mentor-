"""Staff-supplied, permission checked bodies only. There is no URL loader."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from django.core.exceptions import PermissionDenied
from django.core.validators import validate_slug
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from study import diagnostics, mastery
from study.models import AcademicSource, Concept, SyllabusNode

from .models import Chunk, Decision, Document, Embedding
from .providers import Failure, words


def digest(data):
    return hashlib.sha256(data).hexdigest()


def staff(user, permission):
    if (
        not user.is_active
        or not user.is_staff
        or not user.has_perm("intelligence." + permission)
    ):
        raise PermissionDenied


def extract(suffix, data):
    if not isinstance(data, bytes) or not 0 < len(data) <= 2**20:
        raise Failure("size")
    if suffix == ".pdf" and data.startswith(b"%PDF-"):
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).with_name("pdf_worker.py"))],
                input=data,
                timeout=8,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env={},
            )
            if proc.returncode == 3:
                raise Failure("ocr_required")
            if proc.returncode:
                raise Failure("pdf")
            pages = json.loads(proc.stdout)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            raise Failure("pdf") from None
    elif suffix in (".txt", ".md") and not data.startswith(b"%PDF"):
        try:
            pages = [data.decode("utf-8-sig")]
        except UnicodeError:
            raise Failure("encoding") from None
    else:
        raise Failure("format")
    if sum(map(len, pages)) > 100000 or any(
        re.search(r"[\x00-\x08\x0b\x0e-\x1f]", s) for s in pages
    ):
        raise Failure("invalid_text")
    return pages


def split(pages, suffix, size, overlap):
    headings = []
    seen = set()
    for number, page in enumerate(pages, 1):
        for line in re.split(
            r"\n\s*\n|(?=^#{1,6} )", page.replace("\r", ""), flags=re.M
        ):
            text = line.strip()
            if suffix == ".md" and (m := re.match(r"^(#{1,6}) +([^\n]+)", text)):
                level = len(m[1])
                headings = [h for h in headings if h[0] < level] + [(level, m[2][:120])]
                text = text[m.end() :].strip()
            while text:
                end = len(text)
                if end > size:
                    boundary = text.rfind(" ", size // 2, size)
                    end = boundary if boundary > 0 else size
                part = text[:end].strip()
                key = digest(part.encode())
                if words(part) and key not in seen:
                    seen.add(key)
                    if len(seen) > 300:
                        raise Failure("chunk_limit")
                    yield dict(
                        position=len(seen),
                        text=part,
                        headings=[v for _, v in headings],
                        page=number if suffix == ".pdf" else None,
                        digest=key,
                    )
                if end == len(text):
                    break
                text = text[end - overlap :].strip()


def provenance(source, concept, resource, catalog):
    version, mapping = catalog
    node = mapping.get(concept.pk)
    if not (
        source.reference.strip()
        and source.can_import
        and source.can_store
        and node
        and node["subject"] == concept.subject
    ):
        raise Failure("rights")
    if source.category == "Demo":
        if source.syllabus != "demo-v1" or resource or version:
            raise Failure("rights")
    elif not (
        source.category
        in {
            "Original",
            "Authorized material",
            "NCERT",
        }
        and source.verified
        and source.can_redistribute
        and source.checked
        and source.checked <= timezone.localdate()
        and version
        and version.pk != "demo-v1"
        and source.syllabus == version.pk
        and node.get("placement")
    ):
        raise Failure("rights")
    if resource and not (
        resource.active
        and resource.review == "Reviewed"
        and resource.resource
        and resource.version_id == version.pk
        and resource.concept_id == concept.pk
        and resource.code == node.get("placement")
        and resource.resource == source.reference
    ):
        raise Failure("resource")
    return dict(
        source=source.pk,
        category=source.category,
        reference=source.reference,
        edition=source.edition,
        provider=source.provider,
        syllabus=source.syllabus,
        syllabus_version=version.pk if version else "demo-v1",
        checked=source.checked.isoformat() if source.checked else None,
        placement=node,
        concept=concept.pk,
        version=concept.version,
        concept_origin_version=concept.version,
        reused_from_demo=(concept.version == "demo-v1" and source.category != "Demo"),
        resource=resource.pk if resource else None,
    )


def scope_docs(workspace, **filters):
    if (
        workspace not in ("Reviewed", "Demo", "Preview")
        or workspace == "Reviewed"
        and not diagnostics.policy()["ready"]
    ):
        return []
    catalog = mastery.catalog(workspace)
    doc_ws = "Reviewed" if workspace == "Preview" else workspace
    doc_state = (
        "approved"
        if workspace == "Reviewed"
        else ("pending" if workspace == "Preview" else "demo")
    )
    rows = Document.objects.select_related("concept", "source", "resource").filter(
        workspace=doc_ws,
        state=doc_state,
        current=True,
        **filters,
    )
    if workspace == "Reviewed":
        approval = Decision.objects.filter(
            document_id=OuterRef("pk"), state="approved"
        ).exclude(actor_id=OuterRef("uploader_id"))
        rows = rows.filter(
            Exists(approval),
            ~Exists(
                Decision.objects.filter(document_id=OuterRef("pk"), state="revoked")
            ),
        )
    output = []
    for d in rows.order_by("-pk")[:1000]:
        if d.expires and d.expires <= timezone.now():
            continue
        try:
            if provenance_matches(
                d.provenance, provenance(d.source, d.concept, d.resource, catalog)
            ):
                output.append(d)
        except Failure:
            continue
    return output


def provenance_matches(stored, expected):
    """Accept only full canonical snapshots, including the older exact format."""
    if stored == expected:
        return True
    old = {
        k: v
        for k, v in expected.items()
        if k not in ("syllabus_version", "concept_origin_version", "reused_from_demo")
    }
    return not expected["reused_from_demo"] and stored == old


def ingest(
    actor,
    source,
    concept,
    *,
    code,
    title,
    filename,
    data,
    topic="",
    resource=None,
    size=600,
    overlap=60,
    expires=None,
):
    staff(actor, "add_document")
    validate_slug(code)
    if not (
        100 <= size <= 1200
        and 0 <= overlap <= size // 3
        and len(code) <= 80
        and title.strip()
        and len(title) <= 180
        and len(topic) <= 120
    ):
        raise Failure("metadata")
    if expires and (timezone.is_naive(expires) or expires <= timezone.now()):
        raise Failure("expiry")
    suffix = Path(filename).suffix.lower()
    policy = f"paragraph-1/{suffix}/{size}/{overlap}"

    def metadata(lock=False):
        sources = AcademicSource.objects
        s = (sources.select_for_update() if lock else sources).get(pk=source.pk)
        mode = "Demo" if s.category == "Demo" else "Reviewed"
        c = Concept.objects.get(pk=concept.pk)
        node = SyllabusNode.objects.get(pk=resource.pk) if resource else None
        return dict(
            workspace=mode,
            subject=c.subject,
            provenance=provenance(s, c, node, mastery.catalog(mode)),
        )

    meta = metadata()
    if not isinstance(data, bytes) or len(data) > 2**20:
        raise Failure("size")
    error = ""
    try:
        parts = list(split(extract(suffix, data), suffix, size, overlap))
        if not parts:
            raise Failure("empty")
    except Failure as exc:
        error = exc.code
        parts = []
    fields = dict(
        **meta,
        code=code,
        title=title,
        topic=topic,
        digest=digest(data),
        policy=policy,
        expires=expires,
    )
    with transaction.atomic():
        if metadata(True) != meta:
            raise Failure("changed")
        history = Document.objects.filter(source=source, code=code)
        old = history.filter(current=True).first()
        if old and not error and all(getattr(old, k) == v for k, v in fields.items()):
            return old
        if old and not error:
            old.current = False
            old.save(update_fields=["current"])
            Embedding.objects.filter(chunk__document=old).delete()
        state = "demo" if meta["workspace"] == "Demo" else "pending"
        doc = Document.objects.create(
            **fields,
            uploader=actor,
            source=source,
            concept=concept,
            resource=resource,
            version=(
                history.order_by("-version").values_list("version", flat=True).first()
                or 0
            )
            + 1,
            state="failed" if error else state,
            current=not error,
            error=error,
        )
        Chunk.objects.bulk_create([Chunk(document=doc, **p) for p in parts])
        return doc


@transaction.atomic
def review(actor, document, state, reason):
    staff(actor, "review_document")
    doc = Document.objects.select_for_update().get(pk=document.pk)
    transitions = {"pending": {"approved", "rejected"}, "approved": {"revoked"}}
    if (
        not doc.current
        or doc.uploader_id == actor.pk
        or state not in transitions.get(doc.state, set())
        or not reason.strip()
        or len(reason) > 400
    ):
        raise Failure("review")
    if state == "approved" and not provenance_matches(
        doc.provenance,
        provenance(doc.source, doc.concept, doc.resource, mastery.catalog("Reviewed")),
    ):
        raise Failure("changed")
    doc.state = state
    doc.save(update_fields=["state"])
    Decision.objects.create(document=doc, actor=actor, state=state, reason=reason)
    if state == "revoked":
        Embedding.objects.filter(chunk__document=doc).delete()
    return doc
