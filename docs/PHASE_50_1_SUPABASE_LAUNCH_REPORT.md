# Phase 50.1 — Authorized Live Supabase Migration & Private Cloud Handoff

**Date:** 29 December 2026 (IST)  
**Target Database:** Existing Supabase PostgreSQL `17.12` (`orbit` schema, `pgvector 0.8.2`, TLS `verify-full`)  
**Total Financial Expenditure:** **₹0** (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`)

---

## 1. Status Summary
- **Live Supabase Backup:** **VERIFIED**
- **Live Supabase Migrations (`0012 → 0014`):** **VERIFIED**
- **Least-Privilege Runtime Grants (8 new tables):** **VERIFIED**
- **Academic Pack Import (2-Pass Idempotent):** **VERIFIED**
- **Non-Destructive Runtime Smoke Tests & Privilege Denials:** **VERIFIED**
- **Git Release Audit (`main`, `d6f05a0` + `academic_transfer.py` fix):** **VERIFIED**
- **Render Free Web Service Creation & Live URL:** **NOT ATTEMPTED** (owner dashboard step)
- **Brevo Free HTTPS Email API Key & Sender Verification:** **NOT ATTEMPTED** (owner dashboard step)
- **Fresh Student Invite & Real Online E2E:** **NOT ATTEMPTED** (after Render + Brevo live)

## 2. Final Data Transfer Verification & 170 Embedding Delta
- Pack: `.audit/phase50/academic_pack.json` (`22,170,908` bytes, `0600`, git-ignored)
  - File SHA-256: `01ab49c0681effa33a434d485e98842635f05871cb94995ce9dbb644a149f64c`
  - Payload `checksum_sha256` (excluding field itself): `f638426ffceb35146ef520238622961438c0e7db2930d46b3e2fc70102ec2cb7`
- **170 Embedding Reconciliation (Explained & Verified):**
  - Local `db.sqlite3`: `1,586` total embeddings = **`1,416` active (`offline/feature-hash/1-alias2/256`)** + **`170` superseded legacy (`offline/feature-hash/1/256`)**.
  - Active code `embedding_model().identity` = `offline/feature-hash/1-alias2/256`.
  - Orphan embeddings: **`0`** | Chunks without active embedding: **`0`** (`100.0%` coverage).
  - The 170 excluded rows are strictly older v1 vectors retained locally in `db.sqlite3`.
- Portable `intelligence/data/` (`6` JSON files, `~1.0 MB`): scanned clean — `0` emails, `0` API keys, `0` student names, `0` raw OCR/stem/excerpt keys (`api_key_like` regex hit only `"future_probability_disclaimer"`).

## 3. Live Supabase Backup
- Path: `backups/pre-501-20261229-215645-IST/orbit_backup.json.gz` (`0600` inside `0700` dir) + `manifest.json`
- Method: Lossless read-only `psycopg` `COPY TO STDOUT (FORMAT CSV, HEADER true)` across all `54` tables + migration history + sequences + ACL grants (`pg_dump` is not bundled in local embedded PG binaries).
- Size: `17,316` bytes compressed (`83,250` uncompressed) | **SHA-256:** `d42cb96edfeb412d001493e658f52dfe5901bddb1fad2aceec5380174724f2c1`
- State backed up: PG `17.12`, schema `orbit`, `54` tables, `32` migrations, `320` total rows (`24` Demo Qs, `3` concepts: `cell`/`mole`/`ohm`, `2` active non-staff users), **`round_trip_verified: true`**.

## 4. Applied Migrations & Runtime Grants
- Executed via `ORBIT_PROFILE=migrator`: **`study.0012_journey_auth` OK**, **`study.0013_private_preview` OK**, **`study.0014_student_journey_v2` OK**.
- Post-migration schema: **`62` tables**, **`35` migrations**, **`pgvector 0.8.2`**, **`94` FKs**, **`299` indexes**.
- Minimum DML + sequence `USAGE, SELECT` granted to `orbit_runtime` on the 8 new tables:
  - `SELECT`: `study_diagnosticblueprint`
  - `SELECT, INSERT, UPDATE`: `study_accountsecurity`, `study_baselinereportsnapshot`, `study_chapterconfidence`, `study_studentonboarding`
  - `SELECT, INSERT, UPDATE, DELETE`: `study_emailtoken`, `study_previousneetattempt`, `study_registrationinvite`

## 5. Double-Pass Academic Import (Live Supabase)
- Improved `intelligence/academic_transfer.py` from row-by-row `SAVEPOINT`/`update_or_create` to chunked set-based `bulk_create` (`batch_size=100`, per-stage atomic commits) to handle Ireland Supavisor pooler packet/timeout limits cleanly.
- **Pass 1 (`151.1 s`):** `sources=18`, `syllabus_versions=1`, `concepts=265`, `syllabus_nodes=467`, `dependencies=14`, `import_batches=60`, `questions_inserted=11,518`, `secondary_links=3,332`, `documents=268`, `chunks_inserted=1,416`, `embeddings_inserted=1,416`.
- **Pass 2 idempotency (`20.0 s`):** **`questions_inserted=0`, `chunks_inserted=0`, `embeddings_inserted=0`**.
- **Final Verified Live Supabase Counts (`orbit_runtime`):**
  - Substantive Pending: **`11,438`** (**Biology `5,920`, Chemistry `2,767`, Physics `2,751`**)
  - Distinct substantive families: **`2,363`**
  - Stubs: **`56`** | **Approved: `0`**
  - Demo questions: **`48`** (`24` pre-existing Supabase UUID-coded `orbit-demo` rows preserved + `24` local `legacy-*` `orbit-demo` rows imported; **zero impact on `11,438` substantive Pending!**)
  - Total `study_question` rows: **`11,542`**
  - `study_concept`: **`265`** | `study_syllabusnode`: **`467`** | `study_dependency`: **`14`** | `secondary_m2m`: **`3,332`**
  - `intelligence_document`: **`268`** | `intelligence_chunk`: **`1,416`** | `intelligence_embedding`: **`1,416`** (`offline/feature-hash/1-alias2/256` only)
  - `auth_user`: **`3`** (`2` preserved active non-staff users + `1` inactive technical owner `orbit_academic_transfer`)

## 6. Runtime Verification & Limits
- Read inventory time (over Ireland TLS from MacBook): `6.34 s` (multi-query aggregate check; Frankfurt Render ↔ EU-West Supabase will be significantly faster).
- `RUNTIME_WRITE_ROLLBACK_OK: True`, `ROLLBACK_VERIFIED_CLEAN: True`.
- `HISTORICAL_OHM`: `observed_in_sample` (`3` observations) from portable `intelligence/data/`.
- `PRIVILEGE_BOUNDARIES_DENIED`: `select_django_migrations`, `create_table`, `alter_table`, `drop_table` → ALL denied (`ProgrammingError`).
- `ORBIT_AI_MODE=off` fail-closed verified (`academic_tools` / `retrieve_detailed` return `disabled`).
- Process RSS on macOS smoke check: `70.3 MB` *(honest note: NOT a multi-user Gunicorn production peak memory measurement!)*.

## 7. Remaining Owner Steps to Go Live (₹0)
1. **Commit & push** the 1 updated code file (`intelligence/academic_transfer.py`) + Phase 50.1 docs to private GitHub `main`.
2. **Create Render Free Web Service** from `render.yaml` (Frankfurt, Python `3.12.9`, `plan: free`, `buildCommand: sh build.sh`, `startCommand: sh start.sh`, `healthCheckPath: /healthz/`).
3. **Create Brevo free account** (300 emails/day, no CC), verify single sender email, create API v3 key, paste directly into Render Environment (never in chat!).
4. **Paste exact environment variables** from [`.env.production.example`](../.env.production.example) into Render Dashboard.
5. Share the live `https://*.onrender.com` URL so Phase 50.1 Online Acceptance can run!
