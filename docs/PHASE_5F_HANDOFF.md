# Phase 5F Handoff — Unified Orbit AI Brain (Offline Orchestration)

**Date:** 29 December 2026  
**Scope:** Implemented the offline-first, zero-migration **Unified Orbit AI Brain** inside `intelligence`, connecting all existing authoritative Orbit learning engines via typed contracts, deterministic multi-intent routing, a 19-tool allowlisted registry, unified read-only student learning context, 9 evidence-based learning paths, state-fingerprinted idempotent study plan proposals, Hybrid RAG (with Phase 5E.4 reliability fixes!), historical honesty, privacy-first provider routing, and a lightweight `/brain/` UI linked from `/mentor/`.

## Implemented Modules (Zero Schema Migrations!)

| Module | Responsibility |
|---|---|
| [brain_intents.py](../intelligence/brain_intents.py) | `27` deterministic intents (`22` student + `5` guard/clarification) across EN/Hindi/Hinglish, multi-intent detection, time extraction (`"2 hours"` → `120 min`) |
| [brain_tools.py](../intelligence/brain_tools.py) | `19` allowlisted typed tools (`read_only`, `recommendation`, `proposal`) wrapping existing engines; owner/workspace/staff/schema checks; `MAX_TOOLS_PER_TURN = 6`; `16 KB` cap |
| [brain_decisions.py](../intelligence/brain_decisions.py) | Unified read-only `Student Learning Profile`, `9` canonical paths (A–I), `state_fingerprint()` stale-proposal rejection, idempotent `confirm_plan_proposal()` |
| [brain.py](../intelligence/brain.py) | `ask_brain()` orchestrator, pre-retrieval prompt-injection/cross-user/active-assessment/off-topic/prediction guards, privacy-first `route_provider()`, structured citations & audit summary |
| [brain_views.py](../intelligence/brain_views.py) + [brain.html](../intelligence/templates/brain.html) | Authenticated `GET/POST /brain/` & `POST /brain/confirm/` (`@never_cache`, CSRF, session idempotency); linked from `/mentor/` |
| [test_phase5f.py](../intelligence/test_phase5f.py) | Automated acceptance covering 25 core scenarios, multi-intent, tool security, stale proposals, provider routing, assessment lock, and `/brain/` views |

## Retrieval Reliability & Scalability Fixes

- Fixed `\b` word boundaries on `SYMBOL_RE` in [query_understanding.py](../intelligence/query_understanding.py) (killed false `ea` hit inside `"league"`!).
- Added `OFF_TOPIC_DOMAIN_RE` domain guard (**`9/10` domain guard + BM25 gate**) and explicit Hinglish `"current aur voltage"` → `ohm` expansion.
- Exposed `candidate_pool_size`, `candidate_limit`, and `truncated` metadata in `retrieve_detailed()`.
- **Pure-Python BM25 Scalability Benchmark (MacBook Air 24 GB):**
  - `1,416` chunks: tokenize `0.024 s`, median **`14.19 ms`**, peak **`2.85 MB`**
  - `5,000` chunks: tokenize `0.085 s`, median **`48.44 ms`**, peak **`10.14 MB`**
  - `10,000` chunks: tokenize `0.176 s`, median **`96.84 ms`**, peak **`20.20 MB`**

## Verification & Strict Boundaries

- **Ruff `check` + `format --check`:** Clean across all touched/added files. `manage.py check` & `makemigrations --check --dry-run`: `0` issues / `No changes detected`.
- **SQLite (`disposable`):** **`129 / 129` passed** (`8.566 s`).
- **PostgreSQL 17.12 (`127.0.0.1:55432`, stopped cleanly):** **`130 / 130` passed** (incl. `intelligence.orbit10k_checks`).
- **Personal `db.sqlite3`:** **Byte-identical** (`SHA-256 805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`, `11,186,176` B, mode `0600`).
- **Supabase:** Untouched. **External AI spend:** **INR 0** (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`).
- **Academic approvals:** **`0`** approved questions, docs, edges, formulas, misconceptions, or SVGs. **Historical PYQs:** **`0`** (`33` verified metadata records only).
- **No commits/pushes; Phase 5G not started.**
