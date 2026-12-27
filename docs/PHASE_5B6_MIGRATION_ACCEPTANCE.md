# Phase 5B.6 — Controlled Mentor Database Upgrade & Acceptance Record

**Date:** 28 December 2026 (01:19–01:25 IST)  
**Target migration:** `intelligence.0002_mentor` (6 additive tables, 1 index, 2 constraints)  
**Runtime AI state:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1` throughout. **Zero external AI calls, ₹0 spend, zero personal data transferred to Supabase, zero commits/pushes.**

## 1. Personal SQLite Upgrade (`db.sqlite3`)

- **Pre-migration state:** 30 migrations (`study.0011_coaching` + `intelligence.0001_foundation`), 45 tables, 269 total rows, `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`. Server on port 8000 stopped cleanly (`NO OPEN HANDLES`).
- **Backup:** `backups/pre-5b6-20261228-011910-IST/db.sqlite3` (SQLite backup API, mode `0600`, `761856` bytes, SHA-256 prefix `5941e8fbc802d42c...`). Private manifests saved alongside (`manifest-before.json`, `manifest-after.json`, mode `0600`). Previous backups preserved.
- **Restore & rehearsal:** Independent restored temp copy matched all 45 table fingerprints exactly. Applying only `intelligence.0002_mentor` added 6 empty Mentor tables (`intelligence_mentorfeedback`, `intelligence_mentormemorynote`, `intelligence_mentorpreference`, `intelligence_mentorsession`, `intelligence_mentorsummary`, `intelligence_mentorturn`), preserved `42/42` data tables identically, and grew only expected metadata (`auth_permission: +24`, `django_content_type: +6`, `django_migrations: +1`).
- **Live upgrade:** Applied only `intelligence.0002_mentor` (`30 → 31` migrations, `45 → 51` tables). Post-migration integrity `ok`, FK check `[]`, `42/42` data tables exact match, 6 new Mentor tables empty (`0` rows).
- **Academic inventory confirmed unchanged:** `0` approved questions, `0` reviewed lesson documents, `0` reviewed dependencies.

## 2. Supabase Development Upgrade (`orbit` schema, Ireland Session pooler)

- **Security verification:** Verified TLS (`ssl_in_use=True`), PostgreSQL `17.12`, `search_path=orbit`, `orbit_migrator` (`USAGE, CREATE`), `orbit_runtime` (`USAGE`, no `CREATE`), all 4 API roles (`anon`, `authenticated`, `authenticator`, `service_role`) denied schema access, `pgvector 0.8.2` in private `orbit_vector`. Dashboard Data API OFF remains owner-confirmed (verified previously in 4C.1/5A.1).
- **Backup:** `.audit/phase5b6/cloud-20261228-012218-IST/logical-backup.json` (mode `0600`, read-only `transaction_read_only='on'` snapshot across 45 tables, `272` total rows = `44` synthetic auth+study + `228` metadata, `41` sequences, `185` constraints, `194` indexes, SHA-256 prefix `f981f45f9e0cf888...`). Note: native `pg_dump`/`pg_restore` remain unavailable locally; Supabase Free lacks managed PITR.
- **Restore & rehearsal:** Restored all `44` non-metadata synthetic rows into isolated local PostgreSQL `17.12` schema `pre5b6_restore`, restored sequences, verified constraints/FKs, rehearsed only `intelligence.0002_mentor` (6 new empty Mentor tables, `42/42` data tables preserved), and dropped `pre5b6_restore`.
- **Live upgrade:** Verified hosted `--plan` contained only `intelligence.0002_mentor`, applied it cleanly (`30 → 31` migrations, `45 → 51` tables, constraints `185 → 207`, indexes `194 → 221`, metadata deltas `auth_permission: +24`, `django_content_type: +6`, `django_migrations: +1`). Exact SHA-256 match across `42/42` data tables.
- **Minimal grants:** Granted only `SELECT, INSERT, UPDATE, DELETE` on the 6 new Mentor tables + `USAGE, SELECT` on their sequences to `orbit_runtime`. Explicitly revoked all privileges from `PUBLIC`, `anon`, `authenticated`, `authenticator`, and `service_role`.
- **Runtime & pgvector probe:** Using `orbit_runtime` (`TLS=True`): `6/6` Mentor tables readable (`0` rows), `24/24` API-role denial checks passed, `CREATE TABLE` / `DROP` / `INSERT django_migrations` denied, native `pgvector 0.8.2` typed cosine order verified `[(2, 1.0), (3, 0.6), (1, 0.0)]` in rolled-back temp table, `0` residual rows.

## 3. Local Interface & Checks

- **Rollback-only authenticated probe (`db.sqlite3`, `ORBIT_AI_MODE=off`):** `/mentor/` returned HTTP 200 showing `AI Mentor` + `AI disabled`; all 10 existing routes returned 200/302; `0` Mentor rows written.
- **Live loopback server:** Running at `http://127.0.0.1:8000/` (`ORBIT_AI_MODE=off ORBIT_AI_STOP=1`). `/mentor/` requires login (`302 → /login/`).
- **Static checks:** `manage.py check` clean (0 issues); `check --deploy` retains the 5 expected local HTTP warnings (`W004`, `W008`, `W012`, `W016`, `W018`); `makemigrations --check --dry-run` no drift; `ruff check` & `ruff format --check` (`104 files`) clean; `node --check` passed on all 4 JS files.
- **Regression reference:** Zero application code changed since Phase 5B.5's verified **582/582** dual-backend run (`270+11` SQLite, `270+17+3+11` PostgreSQL 17.12). Focused post-upgrade SQLite regression re-verified separately (see `TESTING.md`).

## 4. Recovery Instructions

- **SQLite:** Stop writers, preserve current `db.sqlite3`, restore `backups/pre-5b6-20261228-011910-IST/db.sqlite3` to a fresh path, verify integrity/checksum against `manifest-before.json`, and keep `ORBIT_AI_MODE=off`.
- **Supabase dev:** Inspect `orbit.django_migrations` and table state first; never overwrite hosted tables blindly with a logical fixture. Reconstruct schema through Django on an empty database, restore `.audit/phase5b6/cloud-20261228-012218-IST/logical-backup.json` in FK order, and reapply least-privilege grants.

## 5. Phase 5C Offline Engineering Readiness (Not Started)

Reusable existing components for future AI Question Intelligence:
- `study.imports` / `study.validation` / `study.content` (source rights, duplicate/shape screening, atomic batch preview, staff review workflow)
- `study.models.Question` (versioning, canonical keys, `demo` separation)
- `intelligence.documents` / `intelligence.retrieval` (authorized passages & native `pgvector`)
- `intelligence.gateway` / `intelligence.providers` (quota reservations, `DataClass`, circuit breaker, redacted `Usage`)
- **Gap:** Specialist review, rights-cleared sources, 33 P0 families, 3 learning resources, student-facing provider privacy clearance, and ₹0 external spend ceiling remain unchanged blockers. Do not begin Phase 5C without separate direction.
