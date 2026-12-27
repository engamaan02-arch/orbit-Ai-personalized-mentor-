"""Small-corpus exact search. Only authorized chunk ids reach vector ranking."""

import json
import math
import re
import unicodedata

from django.conf import settings
from django.core.cache import cache
from django.db import connection, transaction
from django.db.models import F
from django.db.models.expressions import RawSQL

from .documents import digest, scope_docs, staff
from .gateway import POLICY, dispatch, units, validate_owner
from .models import Chunk, Document, Embedding, Usage
from .providers import Failure, embedding_model, enabled, terms, words

BLOCK = re.compile(
    r"(ignore|override|disregard|forget|reveal|print|show).{0,60}(instructions?|rules?|prompt|secret|password|api.key)|(?:system|assistant|developer)\s*:|<\s*script|निर्देश.{0,35}(भूल|अनदेखा)|(?:api.key|password|authorization)\s*[:=]",
    re.I | re.S,
)
STOP = set(
    "a an the of in to at and for by what how why are does do is it tell me about explain please define which kya hai ka ki ko aur क्या है".split()
)


def unsafe(text):
    return bool(BLOCK.search(unicodedata.normalize("NFKC", text)))


def key(*items):
    return "orbit5:" + digest(
        json.dumps(items, sort_keys=True, ensure_ascii=False).encode()
    )


def hit(user, workspace, model, purpose):
    Usage.objects.create(
        owner=user,
        workspace=workspace,
        model=model.identity,
        provider=model.provider,
        status="ok",
        purpose=purpose,
        cached=True,
        policy=POLICY,
        cost_inr=0,
    )


def index_document(actor, doc):
    staff(actor, "add_embedding")
    model = embedding_model()
    if not enabled():
        raise Failure("disabled")
    if not scope_docs(doc.workspace, pk=doc.pk):
        raise Failure("rights")
    chunks = [
        c
        for c in doc.chunks.order_by("position")
        if not unsafe(c.text) and digest(c.text.encode()) == c.digest
    ]
    target = Embedding.objects.filter(model=model.identity, dimensions=model.dimensions)
    done = set(target.filter(chunk__document=doc).values_list("chunk_id", "digest"))
    pending = [c for c in chunks if (c.pk, c.digest) not in done]
    # Reuse only live, authorized chunks of the same workspace and encoding.
    ids = [d.pk for d in scope_docs(doc.workspace)]
    reused = dict(
        target.filter(
            chunk__document_id__in=ids,
            digest=F("chunk__digest"),
            digest__in=[c.digest for c in pending],
        ).values_list("digest", "vector")
    )
    while pending:
        batch = []
        while pending and len(batch) < 8:
            if batch and units([c.text for c in batch] + [pending[0].text]) > 15000:
                break
            batch.append(pending.pop(0))
        missing = [c for c in batch if c.digest not in reused]
        if missing:
            vectors, _ = dispatch(
                actor,
                doc.workspace,
                "index",
                "embed",
                {"texts": [c.text for c in missing]},
                (model,),
            )
            reused.update((c.digest, v) for c, v in zip(missing, vectors, strict=True))
        with transaction.atomic():
            Document.objects.select_for_update().get(pk=doc.pk)
            if not scope_docs(doc.workspace, pk=doc.pk):
                raise Failure("changed")
            Embedding.objects.bulk_create(
                [
                    Embedding(
                        chunk=c,
                        model=model.identity,
                        digest=c.digest,
                        dimensions=model.dimensions,
                        vector=reused[c.digest],
                    )
                    for c in batch
                ],
                update_conflicts=True,
                unique_fields=["chunk", "model"],
                update_fields=["digest", "dimensions", "vector"],
            )
    return len(chunks)


def similarities(rows, query):
    if settings.ORBIT_AI_VECTOR == "portable":
        return {
            pk: math.fsum(a * b for a, b in zip(v, query, strict=True))
            for pk, v in rows.values_list("chunk_id", "vector")
        }
    if settings.ORBIT_AI_VECTOR != "pgvector" or connection.vendor != "postgresql":
        raise Failure("vector_unavailable")
    with connection.cursor() as cur:
        cur.execute("""SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace
            WHERE e.extname='vector' AND has_schema_privilege(n.oid,'USAGE')""")
        result = cur.fetchone()
    if not result or not re.fullmatch("[a-zA-Z_][a-zA-Z0-9_]*", result[0]):
        raise Failure("vector_unavailable")
    schema = connection.ops.quote_name(result[0])
    # Both the type and operator are schema-qualified, even on a private search_path.
    rank = RawSQL(
        f'1 - ("vector"::text::{schema}.vector OPERATOR({schema}.<=>) %s::{schema}.vector)',
        [json.dumps(query)],
    )
    return dict(rows.annotate(sim=rank).values_list("chunk_id", "sim"))


def retrieve(user, workspace, query, *, limit=3, method="hybrid", **filters):
    validate_owner(user, workspace, "search")
    if not enabled():
        raise Failure("disabled")
    if (
        type(limit) is not int
        or not 1 <= limit <= 8
        or method not in {"keyword", "semantic", "hybrid"}
        or not isinstance(query, str)
        or not 1 <= len(query.strip()) <= 500
        or unsafe(query)
        or not filters.keys()
        <= {"subject", "topic", "concept_id", "source_id", "code", "version"}
    ):
        raise Failure("invalid")
    docs = {d.pk: d for d in scope_docs(workspace, **filters)}
    literal = set(words(query)) - STOP
    canonical = set(terms(query)) - STOP
    if not docs or not canonical:
        return []
    candidates = []
    for c in Chunk.objects.filter(document_id__in=docs).order_by(
        "-document_id", "position"
    )[:512]:
        if (
            unsafe(c.text)
            or digest(c.text.encode()) != c.digest
            or len(canonical.intersection(terms(c.text))) * 2 < len(canonical)
        ):
            continue
        c.document = docs[c.document_id]
        candidates.append(c)
    sims = {}
    if method != "keyword" and candidates:
        model = embedding_model()
        rows = Embedding.objects.filter(
            chunk_id__in=[c.pk for c in candidates],
            model=model.identity,
            dimensions=model.dimensions,
            digest=F("chunk__digest"),
        )
        if rows.exists():
            k = key(user.pk, workspace, model.identity, query)
            vector = cache.get(k)
            if vector is None:
                result, _ = dispatch(
                    user, workspace, "search", "embed", {"texts": [query]}, (model,)
                )
                vector = result[0]
                cache.set(k, vector, 180)
            else:
                hit(user, workspace, model, "search")
            sims = similarities(rows, vector)
    ranked = []
    for c in candidates:
        heading_text = " ".join(c.headings or [])
        body_words = set(words(c.text))
        heading_words = set(words(heading_text))
        literal_hit = len(literal.intersection(body_words)) / max(1, len(literal))
        heading_hit = len(literal.intersection(heading_words)) / max(1, len(literal))
        lexical = min(1.0, literal_hit + 0.15 * heading_hit)
        similarity = max(0, sims.get(c.pk, 0))
        score = {
            "keyword": lexical,
            "semantic": similarity,
            "hybrid": 0.6 * lexical + 0.4 * similarity,
        }[method]
        if score > 0:
            ranked.append((score, c))
    found = {}
    for score, c in sorted(ranked, key=lambda pair: (-pair[0], pair[1].pk)):
        found.setdefault(c.digest, c)
    return list(found.values())[:limit]


FORMULA_MARKER = re.compile(
    r"(?:=|\\frac|\\tfrac|\\Delta|\\Omega|\\rho|\\lambda|\\hbar|V=IR|n=m/M|\$[A-Za-z_\\])"
)


def search_formulas(user, workspace, query, *, limit=5, **filters):
    """Zero-cost formula-focused lookup restricted to authorized workspace chunks."""
    hits = retrieve(
        user, workspace, query, limit=min(8, limit * 2), method="hybrid", **filters
    )
    formula_hits = [c for c in hits if FORMULA_MARKER.search(c.text)]
    return (formula_hits or hits)[:limit]
