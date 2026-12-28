# Phase 5F Integration Contract — Unified Orbit AI Brain

**Status:** Design contract only (Phase 5F implementation NOT started).  
**Budget & Safety:** `ORBIT_AI_MODE=off` / `ORBIT_AI_STOP=1` by default; hard external API ceiling **INR 0** unless separately authorized.

## 1. Purpose & Non-Negotiable Architecture

Phase 5F coordinates existing deterministic Orbit learning engines through ONE bounded orchestration layer — **never** creating a competing mastery engine, planner, question bank, or permission bypass.

```text
Authenticated UI / Request
  → Workspace & Active-Assessment Guard
  → Offline Query Understanding (intent, Hinglish, symbols, subject hint)
  → Authorized Read-Only Tool Router (12+ tools, strict owner & scope filtering)
  → Hybrid RAG (BM25 + local/pgvector cosine + RRF + exact formula match + off-topic gate)
  → Provider Gateway (offline default; external gated by DataClass + quota + budget)
  → Response Validator (citation grounding, no answer leak, no unverified mastery claims)
  → Proposal-Only Actions (explicit user confirmation required before state mutation)
```

## 2. Subsystem Contracts & Data Ownership

| Subsystem | Service / Module | Access Mode | Output / Provenance |
|---|---|---|---|
| Academic Retrieval | `intelligence.retrieval.retrieve_detailed()` | Read-only (pre-filtered `scope_docs`) | `chunk`, `document_code`, `document_version`, `source_code`, `concept_id`, `review_status`, `bm25_score`, `vector_score`, `rrf_score`, `model_identity` |
| Query Understanding | `intelligence.query_understanding.understand_query()` | Pure offline | `original`, `normalized`, `expanded_tokens`, `symbols`, `intent`, `subject_hint`, `is_hinglish` |
| Knowledge Graph | `study.syllabus` / `study.models.SyllabusNode`, `Dependency` | Read-only | Reviewed placements & direct prerequisite edges (`0` unreviewed leaked) |
| Diagnostic Engine | `study.diagnostics` | Read-only summary; launch via confirmation | Stage, sampled concepts, confirmed/open hypotheses |
| Mastery & Retention | `study.mastery` | Read-only | Evidence sufficiency, confidence calibration, forgetting risk |
| Revision Scheduler | `study.views` / revision queue | Read-only | Due queue, blocked items, overdue priorities |
| Adaptive Study Planner | `study.planner_views` / planner services | Read-only + proposal-only replan | Proposed plan adjustments (requires user confirmation) |
| Coaching Sync | `study.coaching_views` | Read-only (isolated private records) | Mapped topics & upcoming classes |
| Mistake Notebook | `study.models.Mistake` | Read-only (owner-scoped) | Issue-specific root cause & corrective history |
| Historical Intelligence | `intelligence.exam_analytics` / `historical_pipeline` | Read-only (`data_origin` tagged) | Returns `no_data` / unavailable when `0` authorized PYQs exist |
| Mentor Memory | `intelligence.mentor_memory` | Owner + workspace isolated | Preferences, summaries, notes (NEVER treated as verified mastery) |
| Formulas & Misconceptions | Versioned JSON packs / DB | Read-only | `review_state` preserved (`pending_review` invisible in student Reviewed) |
| Provider Gateway | `intelligence.gateway` | Policy-enforced | `DataClass.PRIVATE` fails closed externally; usage & `cost_inr=0` logged |

## 3. Proposal-Only Actions & Consequential Mutations

AI output **cannot** directly mutate:
- Question/document approval state (`Pending → Approved` requires independent human reviewer `orbit_uploader != orbit_reviewer`).
- Attempt grades, mastery scores, or retention evidence.
- Study plan commitments or coaching schedules (must emit a structured `proposed_action` requiring explicit user click/POST).
- Active assessment answers (answer-leak guard blocks revealing canonical keys during open attempts).

## 4. Fallback, Error Handling & Offline Readiness

- **Provider unavailable / AI disabled:** Return deterministic offline grounded excerpts + concept next-step pointers from learning engines (`0` crash, `0` fabricated claims).
- **Missing academic evidence / zero PYQs:** Emit explicit `evidence_unavailable` / `no_authorized_pyqs` status rather than guessing.
- **Off-topic / prompt injection:** Rejected before retrieval or generation (`[]` or `Failure("invalid")`).
- **Offline testability:** Every Phase 5F scenario must pass with `ORBIT_AI_MODE=offline` on disposable SQLite + PostgreSQL 17.12 fixtures while real academic review remains pending.
