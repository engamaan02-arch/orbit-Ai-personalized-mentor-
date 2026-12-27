# Phase 5C Handoff · Offline Acceptance Complete

**Date:** 28 December 2026  
**Scope:** Offline AI Question Intelligence, generation, subject/distractor screening, family/duplicate intelligence, staff `/qi/` workspace, canonical pending-import handoff, academic content acquisition toolkit, local private-artifact permission hardening (`db.sqlite3` `0600`, `.audit/` `0700`), and **Phase 5C.1 controlled persistent upgrades**.

## Persistent database state (upgraded in Phase 5C.1)

- Personal `db.sqlite3`: **32 migrations / 54 tables** (`study.0011_coaching`, `intelligence.0001_foundation`, `intelligence.0002_mentor`, `intelligence.0003_question_intelligence`), mode **`0600`**, `integrity: ok`.
- Supabase dev (`orbit`): **32 migrations / 54 tables**, `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, minimal `orbit_runtime` DML + `12/12` API-role denials, `pgvector 0.8.2` verified.
- See [PHASE_5C1_MIGRATION_ACCEPTANCE.md](PHASE_5C1_MIGRATION_ACCEPTANCE.md) and [PHASE_5D_CONTENT_POPULATION_PLAN.md](PHASE_5D_CONTENT_POPULATION_PLAN.md).

## What is ready offline vs blocked

- **Implemented & offline-tested:**
  - `GenerationRequest`, `QuestionCandidate`, `CandidateReviewEvent` (`intelligence.0003_question_intelligence`)
  - 9 generation strategies + uncalibrated difficulty estimator (`qi_strategies.py`)
  - Physics/Chemistry/Biology/distractor screening (`qi_screening.py`, incl. atom & charge balance)
  - Exact/variant/local-paraphrase family detection (`qi_family.py`)
  - Staff review separation + idempotent pending-only handoff to `study.imports.commit()` (`qi_service.py`)
  - Staff `/qi/` UI (`qi_views.py`, `templates/qi/*.html`, `qi.css`) & read-only admin
  - Content acquisition toolkit (`docs/ACADEMIC_CONTENT_ACQUISITION.md`)
- **Blocked / Pending separate authorization:**
  - Persistent `0003_question_intelligence` upgrade (backup/restore/rehearse/apply)
  - Real academic generation & approval (0 approved questions, 0 approved docs, 0 reviewed edges; 33 P0 families + 3 resources still needed)
  - Student-facing external AI (Gemini minor-audience block, Groq unapproved for private data, ₹0 spend ceiling)
  - Phase 6 (do **not** begin automatically)

## Phase 6 engineering readiness

Once Phase 5C.x database upgrade is authorized and verified, the system has deterministic assessment, diagnostics, mastery, retention, adaptive planning, coaching, RAG, Mentor, and Question Intelligence foundations ready to support Phase 6 (mock/exam delivery or UI/ops milestones) strictly under new explicit direction.
