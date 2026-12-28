"""Hybrid RAG retrieval: BM25 + local/pgvector similarity + RRF + exact formula match.

Only authorized chunk IDs from scope_docs() ever enter lexical or vector ranking.
Preserves full backward compatibility for retrieve(..., method="keyword"|"semantic"|"hybrid")
while adding "bm25", "hybrid_rrf", and structured retrieve_detailed() provenance.
"""

import json
import math
import re
import unicodedata
from collections import Counter

from django.conf import settings
from django.core.cache import cache
from django.db import connection, transaction
from django.db.models import F
from django.db.models.expressions import RawSQL

from .documents import digest, scope_docs, staff
from .gateway import POLICY, dispatch, units, validate_owner
from .models import Chunk, Document, Embedding, Usage
from .providers import Failure, embedding_model, enabled, terms, words
from .query_understanding import expand_typos, is_clearly_off_topic, understand_query

BLOCK = re.compile(
    r"(ignore|override|disregard|forget|reveal|print|show).{0,60}(instructions?|rules?|prompt|secret|password|api.key)|(?:system|assistant|developer)\s*:|<\s*script|निर्देश.{0,35}(भूल|अनदेखा)|(?:api.key|password|authorization)\s*[:=]",
    re.I | re.S,
)
STOP = set(
    "a an the of in to at and for by what how why are does do is it tell me about explain please define which kya hai ka ki ko aur क्या है".split()
)
# Hard safety ceiling on authorized candidate chunks inspected per request (was 512 — missed >60% of 1,416 corpus!).
MAX_CANDIDATE_CHUNKS = 4096
BM25_K1 = 1.5
BM25_B = 0.75
RRF_K = 60
MIN_HYBRID_BM25 = 1.25
MIN_SEMANTIC_ONLY_SIM = 0.15
MIN_OFF_TOPIC_BM25 = 2.0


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
    rank = RawSQL(
        f'1 - ("vector"::text::{schema}.vector OPERATOR({schema}.<=>) %s::{schema}.vector)',
        [json.dumps(query)],
    )
    return dict(rows.annotate(sim=rank).values_list("chunk_id", "sim"))


def _tokenize_for_bm25(text: str) -> list[str]:
    norm = unicodedata.normalize("NFKC", text).casefold()
    base = re.findall(r"[\w\u0900-\u097f]+", norm)
    out: list[str] = []
    for tok in base:
        if len(tok) >= 2:
            out.append(tok)
            if (
                tok.isascii()
                and len(tok) >= 5
                and tok.endswith("s")
                and not tok.endswith(("ss", "us", "is"))
            ):
                out.append(tok[:-1])
    return out


def bm25_score_corpus(
    query_tokens: list[str],
    docs_tokens: list[list[str]],
    title_tokens: list[list[str]],
    *,
    k1: float = BM25_K1,
    b: float = BM25_B,
) -> tuple[list[float], list[int]]:
    """Compute BM25 scores over authorized chunks plus matched query-token counts."""
    n_docs = len(docs_tokens)
    if not n_docs or not query_tokens:
        return [0.0] * n_docs, [0] * n_docs
    q_unique = list(dict.fromkeys(query_tokens))
    df: Counter[str] = Counter()
    doc_tfs: list[Counter[str]] = []
    doc_lens: list[int] = []
    for body_toks, head_toks in zip(docs_tokens, title_tokens, strict=True):
        # Headings & titles carry higher precision weight than body text.
        tf = Counter(body_toks)
        for ht in head_toks:
            tf[ht] += 2
        doc_tfs.append(tf)
        doc_lens.append(len(body_toks) + 2 * len(head_toks))
        for t in q_unique:
            if tf[t] > 0:
                df[t] += 1
    avgdl = sum(doc_lens) / max(1, n_docs)
    idf = {
        t: math.log(1.0 + (n_docs - df[t] + 0.5) / (df[t] + 0.5))
        for t in q_unique
        if df[t] > 0
    }
    scores: list[float] = []
    matched: list[int] = []
    for tf, dl in zip(doc_tfs, doc_lens, strict=True):
        s = 0.0
        hits = 0
        denom_base = k1 * (1.0 - b + b * (dl / max(1.0, avgdl)))
        for t, w_idf in idf.items():
            f = tf[t]
            if f > 0:
                hits += 1
                s += w_idf * (f * (k1 + 1.0)) / (f + denom_base)
        scores.append(s)
        matched.append(hits)
    return scores, matched


def _formula_exact_boost(query_profile, chunk_text: str) -> float:
    if not query_profile.symbols and query_profile.intent != "formula":
        return 0.0
    sub_map = str.maketrans("₀₁₂₃₄₅₆₇₈₉²³", "012345678923")
    low = re.sub(
        r"\s+",
        "",
        unicodedata.normalize("NFKC", chunk_text).translate(sub_map).casefold(),
    )
    boost = 0.0
    for sym in query_profile.symbols:
        if sym and sym in low:
            boost += 0.45
    if query_profile.intent == "formula" and FORMULA_MARKER.search(chunk_text):
        boost += 0.20
    return min(1.0, boost)


def rrf_fuse(ranked_lists: list[list[int]], *, k: int = RRF_K) -> dict[int, float]:
    """Reciprocal Rank Fusion across heterogeneous rankers."""
    fused: dict[int, float] = {}
    for rlist in ranked_lists:
        for rank, item_id in enumerate(rlist, start=1):
            fused[item_id] = fused.get(item_id, 0.0) + 1.0 / (k + rank)
    return fused


def _load_authorized_chunks(workspace, filters, *, max_chunks=MAX_CANDIDATE_CHUNKS):
    docs = {d.pk: d for d in scope_docs(workspace, **filters)}
    if not docs:
        return docs, []
    candidates = []
    for c in Chunk.objects.filter(document_id__in=docs).order_by(
        "-document_id", "position"
    )[:max_chunks]:
        if unsafe(c.text) or digest(c.text.encode()) != c.digest:
            continue
        c.document = docs[c.document_id]
        candidates.append(c)
    return docs, candidates


def retrieve_detailed(
    user,
    workspace,
    query,
    *,
    limit=3,
    method="hybrid_rrf",
    max_per_doc=2,
    **filters,
):
    """Structured hybrid retrieval returning provenance, scores, intent, and ranks."""
    validate_owner(user, workspace, "search")
    if not enabled():
        raise Failure("disabled")
    if (
        type(limit) is not int
        or not 1 <= limit <= 8
        or method not in {"keyword", "bm25", "semantic", "hybrid", "hybrid_rrf"}
        or not isinstance(query, str)
        or not 1 <= len(query.strip()) <= 500
        or unsafe(query)
        or not filters.keys()
        <= {"subject", "topic", "concept_id", "source_id", "code", "version"}
    ):
        raise Failure("invalid")
    profile = understand_query(query)
    if is_clearly_off_topic(query, profile):
        return []
    docs, candidates = _load_authorized_chunks(workspace, filters)
    literal = set(words(query)) - STOP
    canonical = set(terms(query)) - STOP
    if not docs or not candidates or (not profile.expanded_tokens and not canonical):
        return []

    # Prepare tokenized corpus once for BM25 + safe typo expansion
    docs_tokens = [_tokenize_for_bm25(c.text) for c in candidates]
    head_tokens = [
        _tokenize_for_bm25(
            " ".join(
                [
                    c.document.title or "",
                    c.document.concept_id or "",
                    " ".join(c.headings or []),
                ]
            )
        )
        for c in candidates
    ]
    vocab = set()
    for ts, hs in zip(docs_tokens, head_tokens, strict=True):
        vocab.update(ts)
        vocab.update(hs)
    typo_extras = expand_typos(profile.tokens, vocab)
    q_bm25_tokens = list(dict.fromkeys(list(profile.expanded_tokens) + typo_extras))
    bm25_scores, bm25_hits = bm25_score_corpus(q_bm25_tokens, docs_tokens, head_tokens)

    # Vector similarity strictly over authorized chunks (same embedding identity & digest)
    sims = {}
    model = None
    if method in {"semantic", "hybrid", "hybrid_rrf"}:
        model = embedding_model()
        # Narrow vector lookup to top BM25 pool when corpus is large, keeping exact PG/portable support
        vec_pool_ids = [c.pk for c in candidates]
        rows = Embedding.objects.filter(
            chunk_id__in=vec_pool_ids,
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

    # Build per-chunk signals
    max_bm25 = max(bm25_scores) if bm25_scores else 0.0
    enriched = []
    for idx, c in enumerate(candidates):
        bm25_raw = bm25_scores[idx]
        matched_cnt = bm25_hits[idx]
        sim_raw = max(0.0, sims.get(c.pk, 0.0))
        f_boost = _formula_exact_boost(profile, c.text)
        # Mild subject-hint tie-breaker (never hides authorized cross-subject docs)
        subj_boost = (
            0.08
            if profile.subject_hint and c.document.subject == profile.subject_hint
            else 0.0
        )
        body_words = set(words(c.text))
        head_words = set(words(" ".join(c.headings or [])))
        lit_hit = len(literal.intersection(body_words)) / max(1, len(literal))
        head_hit = len(literal.intersection(head_words)) / max(1, len(literal))
        legacy_lex = min(1.0, lit_hit + 0.15 * head_hit)
        enriched.append(
            {
                "chunk": c,
                "bm25": bm25_raw,
                "bm25_norm": (bm25_raw / max_bm25) if max_bm25 > 0 else 0.0,
                "matched": matched_cnt,
                "sim": sim_raw,
                "formula_boost": f_boost,
                "subj_boost": subj_boost,
                "legacy_lex": legacy_lex,
            }
        )

    # Scale-aware off-topic gate: on large corpora require >=2 matched tokens,
    # a single-token scientific query, or an exact formula/symbol hit.
    n_cand = len(candidates)
    bm25_min = 0.05 if n_cand < 10 else min(MIN_HYBRID_BM25, 0.25 * math.log1p(n_cand))
    off_topic_min = (
        0.05 if n_cand < 10 else min(MIN_OFF_TOPIC_BM25, 0.35 * math.log1p(n_cand))
    )
    single_term_q = len(q_bm25_tokens) <= 2

    def _passes_evidence(e):
        if n_cand < 30:
            return e["bm25"] >= off_topic_min or (
                e["matched"] >= 1 and e["sim"] >= 0.18
            )
        if e["formula_boost"] > 0:
            return True
        if single_term_q:
            return e["matched"] >= 1 and e["bm25"] >= off_topic_min
        return e["matched"] >= 2 and e["bm25"] >= off_topic_min

    # Rank fusion / scoring by requested method
    if method == "keyword":
        ranked = [
            (e["legacy_lex"], e)
            for e in enriched
            if e["legacy_lex"] > 0 and e["matched"] >= 1
        ]
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["chunk"].pk))
    elif method == "bm25":
        ranked = [
            (e["bm25"] + 2.0 * e["formula_boost"], e)
            for e in enriched
            if e["bm25"] >= bm25_min and e["matched"] >= 1
        ]
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["chunk"].pk))
    elif method == "semantic":
        ranked = [(e["sim"], e) for e in enriched if e["sim"] >= MIN_SEMANTIC_ONLY_SIM]
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["chunk"].pk))
    elif method == "hybrid":
        ranked = []
        for e in enriched:
            if e["bm25"] < bm25_min and e["sim"] < MIN_SEMANTIC_ONLY_SIM:
                continue
            sc = (
                0.55 * e["bm25_norm"]
                + 0.30 * e["sim"]
                + 0.15 * e["formula_boost"]
                + e["subj_boost"]
            )
            if _passes_evidence(e):
                ranked.append((sc, e))
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["chunk"].pk))
    else:  # hybrid_rrf (default for retrieve_detailed)
        bm25_rank = [
            e["chunk"].pk
            for e in sorted(
                (x for x in enriched if x["bm25"] >= bm25_min),
                key=lambda x: (-x["bm25"], x["chunk"].pk),
            )[:60]
        ]
        vec_rank = [
            e["chunk"].pk
            for e in sorted(
                (x for x in enriched if x["sim"] >= 0.15),
                key=lambda x: (-x["sim"], x["chunk"].pk),
            )[:60]
        ]
        exact_rank = [
            e["chunk"].pk
            for e in sorted(
                (x for x in enriched if x["formula_boost"] > 0),
                key=lambda x: (-x["formula_boost"], -x["bm25"], x["chunk"].pk),
            )[:30]
        ]
        fused = rrf_fuse([bm25_rank, bm25_rank, vec_rank, exact_rank])
        by_pk = {e["chunk"].pk: e for e in enriched}
        ranked = []
        for pk, rrf_sc in fused.items():
            e = by_pk[pk]
            # Off-topic gate: require meaningful lexical evidence (not pure vector hash collision!)
            if not _passes_evidence(e):
                continue
            sc = rrf_sc + 0.008 * e["formula_boost"] + 0.003 * e["subj_boost"]
            e["rrf"] = rrf_sc
            ranked.append((sc, e))
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["chunk"].pk))

    # Deduplicate by digest and cap chunks per document for diversity
    seen_digests: set[str] = set()
    per_doc: Counter[int] = Counter()
    results = []
    for score, e in ranked:
        c = e["chunk"]
        if c.digest in seen_digests:
            continue
        if max_per_doc and per_doc[c.document_id] >= max_per_doc:
            continue
        seen_digests.add(c.digest)
        per_doc[c.document_id] += 1
        d = c.document
        results.append(
            {
                "chunk": c,
                "score": round(score, 6),
                "rank": len(results) + 1,
                "document_code": d.code,
                "document_version": d.version,
                "source_code": d.source_id,
                "concept_id": d.concept_id,
                "subject": d.subject,
                "review_status": d.state,
                "workspace": d.workspace,
                "intent": profile.intent,
                "bm25_score": round(e["bm25"], 4),
                "vector_score": round(e["sim"], 4),
                "rrf_score": round(e.get("rrf", 0.0), 6),
                "formula_boost": round(e["formula_boost"], 4),
                "model_identity": model.identity if model else "lexical-only",
                "candidate_pool_size": n_cand,
                "candidate_limit": MAX_CANDIDATE_CHUNKS,
                "truncated": n_cand >= MAX_CANDIDATE_CHUNKS,
            }
        )
        if len(results) >= limit:
            break
    return results


def retrieve(user, workspace, query, *, limit=3, method="hybrid", **filters):
    """Backward-compatible chunk list API backed by hybrid BM25+vector retrieval."""
    return [
        item["chunk"]
        for item in retrieve_detailed(
            user, workspace, query, limit=limit, method=method, **filters
        )
    ]


FORMULA_MARKER = re.compile(
    r"(?:=|\\frac|\\tfrac|\\Delta|\\Omega|\\rho|\\lambda|\\hbar|V=IR|n=m/M|\$[A-Za-z_\\])"
)


def search_formulas(user, workspace, query, *, limit=5, **filters):
    """Zero-cost formula-focused lookup restricted to authorized workspace chunks."""
    hits = retrieve(
        user, workspace, query, limit=min(8, limit * 2), method="hybrid_rrf", **filters
    )
    formula_hits = [c for c in hits if FORMULA_MARKER.search(c.text)]
    return formula_hits[:limit]
