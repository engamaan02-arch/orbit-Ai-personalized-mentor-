# Phase 5B Handoff · Offline Acceptance Complete

**Date:** 28 December 2026  
**Status:** Phases **5B.1–5B.6 complete** (`582/582` isolated Phase 5B.5 baseline + controlled persistent upgrades on personal SQLite and Supabase dev).  
**Persistent databases:** Both personal `db.sqlite3` and Supabase dev (`orbit` schema) are now at **31 migrations / 51 tables** (`study.0011_coaching` + `intelligence.0001_foundation` + `intelligence.0002_mentor`), with `ORBIT_AI_MODE=off` and `ORBIT_AI_STOP=1`. See [PHASE_5B6_MIGRATION_ACCEPTANCE.md](PHASE_5B6_MIGRATION_ACCEPTANCE.md).

## Completed in 5B.1–5B.5

- Additive migration `intelligence.0002_mentor` (6 models: `MentorPreference`, `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorFeedback`; no `StudentMediaUpload`).
- Memory service (`mentor_memory.py`), 9 teaching modes + adaptive strategy (`mentor_modes.py`), minimized read-only context builder (`mentor_context.py`), strict validators & leak guard (`mentor_validate.py`), orchestrator (`mentor.py`), `/mentor/` UI (`mentor_views.py`, `mentor.html`, `mentor.{css,js}`), read-only `MentorFeedbackAdmin`.
- Dual-backend upgrade rehearsals preserved `110` synthetic rows with `12` additive `intelligence_*` tables on both SQLite and PostgreSQL 17.12.
- Concurrency checks verified idempotent `request_id` and sequential turn ordering under two simultaneous PostgreSQL connections.

## Phase 5B.6 · Controlled Upgrade Procedure (requires separate authorization)

1. Obtain explicit authorization naming the target database (personal SQLite and/or Supabase dev).
2. Keep `ORBIT_AI_MODE=off` and `ORBIT_AI_STOP=1`. Stop writers on the target.
3. Take a private backup (SQLite API backup / protected Supabase logical snapshot) and prove an independent restore matches row fingerprints across all 45 existing tables.
4. Rehearse **only** `intelligence.0002_mentor` on the restored copy; confirm 6 new empty tables, new permissions/content types, and 0 modified historical rows.
5. Apply `intelligence.0002_mentor` to the authorized target, verify ledger `30 → 31`, check constraints/FKs, run rollback-only smoke read of `/mentor/` (safe disabled state), and keep the recovery copy.

## Phase 5B.7 · External & Academic Acceptance Requirements (blocked)

- **Provider eligibility:** Gemini student-facing activation remains **blocked** by Google minor-audience and unpaid data-handling terms. Groq student-data transfer remains **unapproved**. Hard API budget stays **₹0**.
- **Academic content pack:** Minimum **3–6 priority concepts** with dual-reviewed rights-cleared `intelligence.Document` passages (`uploader != reviewer`), zero question-bank answer leakage, reviewed syllabus placements/dependencies, and Hindi/Hinglish glossary QA. Full `Reviewed` pilot still requires **33 P0 question families** and **3 reviewed learning resources**.
- **Operational work:** Shared multi-host quota/abuse throttling, hosted latency reduction, and `db.sqlite3` (`0600`) / `.audit` (`0700`) permission tightening before any public/cloud student launch.

## Phase 5C readiness

Do **not** begin Phase 5C automatically. Complete 5B.6 only under separate authorization, and keep live external tutoring disabled until 5B.7 gates close.
