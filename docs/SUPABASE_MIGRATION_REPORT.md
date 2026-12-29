# Supabase Preflight & Cross-Database Migration Rehearsal Report

**Date:** 29 December 2026 (IST)  
**Live Supabase Mutation Status:** **`NOT ATTEMPTED` (Read-only preflight only — awaiting explicit owner approval).**

## 1. Live Supabase Read-Only Preflight (29 Dec 2026)
- Connected via `config/supabase_preflight.py` (`read_private('migrator')`, TLS `verify-full`, `prod-ca-2021.crt`, `SET TRANSACTION READ ONLY`).
- **PostgreSQL:** `17.12` (`170012`), `ssl=True`, `schema=orbit`, `schemas=['orbit']`, **`pgvector=0.8.2`**.
- **Current migrations:** `32` (`study.0011_coaching`, `intelligence.0003_question_intelligence`).
- **Pending migrations for live upgrade:** `study.0012_journey_auth`, `study.0013_private_preview`, `study.0014_student_journey_v2` (`32 → 35`).
- **Current tables:** `54` (`questions=24`, `concepts=3`, `docs=0`, `users=2` synthetic dev rows).
- **Least-privilege check:** `orbit_runtime` confirmed denied `SELECT` on `django_migrations`.

## 2. Pre-Transfer UUID Audit (Critical Catch)
Audited all `UUIDField` columns across all `63` SQLite tables in `db.sqlite3` (read-only):
- **`study_importbatch.token` rowid `60`:** legacy non-hex string `'phase484wavev1000000000000000001'` (`211` linked Phase 48.4 questions).
- **Fix applied (non-destructive to `db.sqlite3`):** `intelligence/academic_transfer.py` uses `.only("id", "digest", "count", "report")` and `.defer("batch__token")` so exported JSON omits legacy tokens and PostgreSQL generates valid `uuid4` tokens on import.
- All other `UUIDField` columns: `0` invalid rows.

## 3. Zero-PII Export Pack
- File: `.audit/phase50/academic_pack.json` (private, `0600`, git-ignored)
- Size: `22,170,908` bytes (`21 MB`)
- SHA-256: `f638426ffceb35146ef520238622961438c0e7db2930d46b3e2fc70102ec2cb7`
- Excludes: `auth_user`, `django_session`, `Profile`, `Attempt`, `Mistake`, `StudyPlan`, `Diagnostic*`, `Mentor*`, `Coaching*`, `Usage`, raw PDFs, copyrighted excerpts.
- Personal `db.sqlite3` SHA-256 unchanged: `6af92a6e09879f1047ac0acb51ff2300c504e8fe67531c7ed91b83e9d6f52218`.

## 4. Local PostgreSQL 17.12 Double-Pass Rehearsal
- Target: disposable `orbit_lab` (`127.0.0.1:55432`, stopped cleanly afterward).
- Clean schema replay: **`35` migrations, `62` tables**.
- **Pass 1 import** succeeded cleanly with exact counts:
  - `sources`: `18` | `syllabus_versions`: `1` | `concepts`: `265` | `syllabus_nodes`: `467` | `dependencies`: `14`
  - `questions`: `11,518` (`pending=11,494`, **`approved=0`**, `demo=24`)
  - `secondary_m2m`: `3,332` | `documents`: `268` | `chunks`: `1,416` | `embeddings`: `1,416`
  - `unicode_questions`: `8,328` | `null_batch_tokens`: `0` | `q_seq`: `(11518, 11518)`
  - `auth_user`: `1` (`orbit_academic_transfer`, `is_staff=False`, `is_active=False`, no email/login)
- **Pass 2 idempotency (`1.9 s`):** `questions_inserted=0`, `chunks_inserted=0`, `embeddings_inserted=0`, `checksum_verified=True`, `pii_excluded=True`.

## 5. Owner-Approved Live Execution Steps (Run Only After Approval)
1. Back up Supabase `orbit` schema (`pg_dump` or Supabase dashboard snapshot).
2. Run migrations using `ORBIT_PROFILE=migrator` (`config.supabase_settings`): `migrate`.
3. Grant minimum required table/sequence privileges on new `0012–0014` tables to `orbit_runtime` (mirroring Phase 5B.6/5C.1 procedure).
4. Import `.audit/phase50/academic_pack.json` once via `transfer_academic_pack import ... --allow-target` (then optionally verify pass 2 = `0` inserts).
5. Create staff owner account, issue single-use private invite for Areeba, and grant isolated `Preview` access via `/preview/access/`.
