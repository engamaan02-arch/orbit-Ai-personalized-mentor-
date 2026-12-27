# Phase 5C.1 — Controlled Question Intelligence Database Upgrade Record

**Date:** 28 December 2026 (01:38–01:41 IST)  
**Target migration:** `intelligence.0003_question_intelligence` (3 additive tables, 3 indexes, 1 unique constraint)  
**Runtime AI state:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1` throughout. **Zero external AI calls, ₹0 spend, zero personal data transferred to Supabase, zero academic approvals, zero commits/pushes.**

## 1. Personal SQLite Upgrade (`db.sqlite3`)

- **Pre-migration state:** `31` migrations, `51` tables, mode `0600`, `integrity: ok`, FK check `[]`. Port 8000 stopped cleanly (`NO OPEN HANDLES`).
- **Backup:** `backups/pre-5c1-20261228-013843-IST/db.sqlite3` (SQLite backup API, mode `0600`, `872448` bytes, SHA-256 prefix `f1051399f5c9f82f...`). Private `manifest-before.json` and `manifest-after.json` saved alongside (`0600`).
- **Restore & rehearsal:** Restored temp copy matched all `51` table fingerprints identically. Rehearsing only `intelligence.0003_question_intelligence` added 3 empty tables (`intelligence_candidatereviewevent`, `intelligence_generationrequest`, `intelligence_questioncandidate`), preserved `48/48` data tables verbatim, and added expected metadata (`auth_permission: +13`, `django_content_type: +3`, `django_migrations: +1`).
- **Live upgrade:** Applied only `intelligence.0003_question_intelligence` (`31 → 32` migrations, `51 → 54` tables). Integrity `ok`, FK `[]`, `48/48` data tables exact match, `3` new tables empty, `db.sqlite3` mode **`0600`**.

## 2. Supabase Development Upgrade (`orbit` schema, Ireland Session pooler)

- **Security verification:** `TLS=True`, PostgreSQL `17.12`, `search_path=orbit`, `orbit_migrator` (`USAGE, CREATE`), `orbit_runtime` (`USAGE`, no `CREATE`), all 4 API roles (`anon`, `authenticated`, `authenticator`, `service_role`) denied schema access, `pgvector 0.8.2` in private `orbit_vector`. Dashboard Data API OFF remains owner-confirmed.
- **Backup:** `.audit/phase5c1/cloud-20261228-013857-IST/logical-backup.json` (mode `0600`, `read_only=on`, `51` tables, `303` total rows, `47` sequences, `207` constraints, `221` indexes, SHA-256 prefix `c51b0cd4a79cd90c...`). Local `pg_dump`/`pg_restore` remain unavailable; Supabase Free lacks managed PITR.
- **Restore & rehearsal:** Restored `44` non-metadata synthetic rows + sequences into local PostgreSQL `17.12` schema `pre5c1_restore`, verified constraints/FKs, rehearsed only `intelligence.0003_question_intelligence` (`3` new empty tables, `48/48` data tables preserved), dropped `pre5c1_restore`, and stopped local PG lab.
- **Live upgrade:** Hosted `--plan` showed only `intelligence.0003_question_intelligence`, applied cleanly (`31 → 32` migrations, `51 → 54` tables, constraints `207 → 226`, indexes `221 → 260`, metadata deltas `auth_permission: +13`, `django_content_type: +3`, `django_migrations: +1`). Exact SHA-256 match across `48/48` data tables.
- **Minimal grants:** Granted only `SELECT, INSERT, UPDATE, DELETE` + sequence `USAGE, SELECT` on the 3 new tables to `orbit_runtime`. Explicitly revoked ALL from `PUBLIC`, `anon`, `authenticated`, `authenticator`, and `service_role`.
- **Runtime & pgvector probe:** `orbit_runtime` (`TLS=True`): `3/3` QI tables readable (`0` rows), `12/12` API-role denials, `CREATE TABLE` / `DROP QI` / `INSERT ledger` denied, native `pgvector 0.8.2` cosine order `[(2, 1.0), (3, 0.6), (1, 0.0)]` in rolled-back temp table, `0` residual rows.

## 3. Exact Current Academic Inventory (Both Databases)

| Item | Personal `db.sqlite3` | Supabase dev (`orbit`) |
| --- | ---: | ---: |
| Demo questions (unverified) | 24 (`ohm`/`mole`/`cell`: 2 each × Diagnostic/Guided/Retest/Retention) | 24 |
| Pending questions | 0 | 0 |
| Approved questions | 0 | 0 |
| Distinct question families | 24 (all Demo) | 24 (all Demo) |
| Academic sources | 1 (`orbit-demo`, Demo) | 1 (`orbit-demo`, Demo) |
| Official paper / PYQ sources | 0 | 0 |
| Syllabus versions | 0 | 0 |
| Official syllabus units / internal topics | 0 / 0 | 0 / 0 |
| Learning objectives (`Concept`) | 3 (`Physics: 1`, `Chemistry: 1`, `Biology: 1`) | 3 |
| Reviewed syllabus placements | 0 | 0 |
| Reviewed prerequisite dependencies | 0 | 0 |
| Reviewed learning resources | 0 | 0 |
| Imported / reviewed lesson documents | 0 / 0 | 0 / 0 |
| Document chunks / embeddings | 0 / 0 | 0 / 0 |

## 4. Verification & Local URLs

- **Focused post-upgrade SQLite regression** (`intelligence.test_qi`, `intelligence.test_mentor`, `study.test_content`, `study.test_database`, `study.test_portability`, `study.test_supabase_preflight`): **64/64 passed in 3.172 s** *(overlaps Phase 5C historical `608/608`, not added)*.
- **Rolled-back auth probe:** Anon `/qi/` → `302 /login/`; student `/qi/` → `403`, `/mentor/` → `200` (`AI disabled`); temp staff `/qi/`, `/admin/study/question/import/`, `/admin/study/question/coverage/`, `/admin/` → `200`.
- **Static checks:** `manage.py check` clean; `check --deploy` retains 5 expected local warnings (`W004`, `W008`, `W012`, `W016`, `W018`); `makemigrations --check --dry-run` no drift; Ruff (`114 files formatted`) & 4 JS checks OK.
- **Verified URLs (`http://127.0.0.1:8000`, `ORBIT_AI_MODE=off`):**
  - Dashboard: `/` (login required)
  - AI Mentor: `/mentor/` (login required)
  - Source lab: `/ai/` (login required)
  - Question Intelligence: `/qi/` (**staff only**, non-staff → `403`)
  - Admin: `/admin/` (**staff only**)
  - Question bank management: `/admin/study/question/` (**staff only**)
  - Import interface: `/admin/study/question/import/` (**staff + `add_question`**)
  - Coverage dashboard: `/admin/study/question/coverage/` (**staff + `view_question`**)
