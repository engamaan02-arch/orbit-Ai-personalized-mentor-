# Phase 5E.4 Handoff — Hybrid RAG, Query Understanding & Review Readiness

**Date:** 29 December 2026  
**Scope:** Restarted stale local server (`--noreload` pre-5E daemon), fixed **two critical silent truncation bugs** (`retrieval.py[:512]` and `documents.py::scope_docs[:100]`), implemented zero-dependency **Hybrid RAG** (`BM25 + feature-hash/pgvector + exact formula boost + RRF + scale-aware off-topic gate`) and offline **Hinglish/formula/intent query understanding**, evaluated `intfloat/multilingual-e5-small` vs pure-Python Hybrid RAG, rehearsed version-aware batched reindexing & rollback, audited `154` lessons + `orb10-n29` + `10` SVGs, built P0 reviewer packets (`ohm`, `mole`, `cell`), documented the **Phase 5F Integration Contract**, and verified SQLite + PostgreSQL 17.12 regression.

## Confirmed Bugs Fixed

1. **`intelligence/retrieval.py` hard `[:512]` chunk cap:** Previously dropped `904 / 1,416` chunks (`64%` of corpus!) before ranking, plus a half-token drop that discarded valid natural-language/Hinglish queries. Fixed with bounded `MAX_CANDIDATE_CHUNKS = 4096` + pure-Python IDF-weighted BM25 (`k1=1.5, b=0.75`) + exact formula/symbol boost + scale-aware off-topic rejection gate.
2. **`intelligence/documents.py::scope_docs()` hard `[:100]` doc cap:** Previously silently hid `168 / 268` lesson documents (`63%` of syllabus!) from retrieval, Mentor, and AI tools. Raised to bounded `[:1000]`.
3. **Stale local server daemon (`task-474`):** Restarted fresh with `ORBIT_AI_MODE=off ORBIT_AI_STOP=1` (`task-1142`) — `/historical/` fixed `404 → 302` (unauth) / `403` (student) / `200` (staff); `/qi/` shows live `3,025` eligible / `6,975` quarantined.

## Key Artifacts

- [HYBRID_RAG_ARCHITECTURE.md](HYBRID_RAG_ARCHITECTURE.md)
- [RETRIEVAL_BENCHMARK_5E4.md](RETRIEVAL_BENCHMARK_5E4.md)
- [PHASE_5F_INTEGRATION_CONTRACT.md](PHASE_5F_INTEGRATION_CONTRACT.md)
- Code: [query_understanding.py](../intelligence/query_understanding.py), [retrieval.py](../intelligence/retrieval.py), [documents.py](../intelligence/documents.py), [mentor.py](../intelligence/mentor.py), [academic_tools.py](../intelligence/academic_tools.py), [test_phase5e4.py](../intelligence/test_phase5e4.py).
- Protected private artifacts (`0600`): `.audit/phase5e4/retrieval_benchmark_105.json`, `.audit/phase5e4/reviewer_packets/{ohm,mole,cell}.json`.

## Strict Boundaries Preserved

- **Personal `db.sqlite3`:** **100% untouched** (exact SHA-256 `805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`, `11,186,176` B, mode `0600`).
- **Supabase:** Untouched.
- **External AI API spend:** **INR 0** (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`).
- **Academic approvals:** **`0`** approved questions, docs, edges, formulas, misconceptions, or SVGs.
- **Git / Phase 5F:** No commits/pushes; full Phase 5F implementation not started.
