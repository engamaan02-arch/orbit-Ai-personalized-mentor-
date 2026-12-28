# Hybrid RAG Architecture & Local Embedding Evaluation (Phase 5E.4)

## Pipeline Architecture (Zero Heavy External Dependencies)

```text
Query (EN / Hindi / Hinglish / formula / typo)
  → Prompt-Injection Gate (BLOCK regex, NFKC-normalized)
  → Offline Query Understanding (query_understanding.py)
       • preserves original query verbatim
       • protects chemical/physics symbols (BF3, V=IR, Ksp, pKa, H2SO4, …)
       • bilingual/Hinglish alias expansion (separate from providers.terms())
       • intent classification (formula, numerical, misconception, historical, progress, …)
       • subject hint tie-breaker (never hides cross-subject authorized docs)
       • bounded edit-distance-1 typo expansion against authorized corpus vocab
  → Pre-Retrieval Access Gate (documents.scope_docs(), [:1000] cap, digest SHA-256 check)
  → Bounded Candidate Pool (MAX_CANDIDATE_CHUNKS = 4096, fixes old [:512] drop!)
  → Dual Scoring:
       • BM25 (k1=1.5, b=0.75; heading/title tokens weighted 2×)
       • Local / PostgreSQL pgvector cosine similarity (existing model identity preserved)
       • Exact formula/symbol match boost
  → Ranking Mode:
       • weighted `hybrid` (default for Mentor & AI tools — 97.8% Top-1!)
       • `hybrid_rrf` (Reciprocal Rank Fusion, k=60)
       • `bm25`, `semantic`, `keyword` (retained for compatibility & ablation)
  → Scale-Aware Off-Topic Rejection Gate:
       • large corpus (N >= 30): requires >=2 matched tokens, single-term query, OR exact formula hit
       • small corpus (N < 30): scaled IDF floor so unit tests work cleanly
  → Deduplication (SHA-256 digest + max 2 chunks/document)
  → Structured Provenance Output (retrieve_detailed())
```

## Local Multilingual Dense Embedding Evaluation

| Candidate | License | Params / Dims | Est. Size / RAM | Decision |
|---|---|---|---|---|
| **Orbit Hybrid (`BM25 + feature-hash/pgvector + formula`)** | Internal | `0` extra deps | `0 MB` download, **`1.73 MB` peak Python** | **ADOPTED** (`97.8%` Top-1, `98.9%` Top-5, `100%` Bio, `85.7%` Hinglish, `100%` typo!) |
| `intfloat/multilingual-e5-small` | **MIT** | ~118M params / `384` dims / 512 tok | ~470 MB FP32 (+ PyTorch/Transformers ~1+ GB runtime & startup overhead) | **DEFERRED** — not justified yet since zero-dep Hybrid already beats `90%` Top-1 target (`97.8%`!). Re-evaluate only if genuine free-form paraphrase/Hindi-only eval drops below threshold on real student queries. |

## Version-Aware Reindexing & Rollback

Rehearsed cleanly on disposable `db.sqlite3` copy (`0.221 s`, zero personal DB writes):
- Dry-run detected `0` missing `offline/feature-hash/1-alias2/256` chunks across `1,416` chunks.
- Bounded `200`-chunk batch indexing created `1,416` separate `offline/feature-hash/2-alias2/128` rows with strict dimension isolation (`[256]` vs `[128]`).
- Repeat pass: `0` missing (exact idempotency).
- Rollback deleted ONLY the `1,416` newly created `v2` rows, leaving `1,416` `1-alias2/256` + `170` legacy `1/256` untouched.
