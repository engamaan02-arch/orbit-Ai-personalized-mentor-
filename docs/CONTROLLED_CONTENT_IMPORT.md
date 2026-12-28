# Controlled Personal SQLite Content Import Report (Phase 5E.2)

## Pre-Import Safeguards

1. **Active handles check:** `lsof db.sqlite3` returned empty (no conflicting writers).
2. **Pre-5E.2 backup:** `backups/pre-5e2-20261228-230649-IST/db.sqlite3` (`2,506,752` B, mode `0600`, file SHA-256 `169c223ee63eb63f28a5ca538a60f4820c04f9b9b998a73e30d9b6e80d531c8f`).
3. **Row-by-row parity vs live pre-import DB:** All `54/54` tables matched bit-for-bit (`PRAGMA integrity_check = ok`, `0` FK errors).
4. **Disposable restoration rehearsal:** `.audit/phase5e2/import_5e2.py` passed Pass 1 (`0.769 s`) and Pass 2 idempotency (`0.068 s`) on a restored disposable backup copy before touching personal `db.sqlite3`.
5. **Rehearsal guard preserved:** `intelligence/orbit10k.py::import_pack()` kept its `ensure_rehearsal_target()` guard intact. Personal import used the canonical `study.imports.commit()` in `250`-row atomic batches and `manage.py ingest_pending_lessons`.

## Persisted Import Steps (Personal `db.sqlite3`)

1. **`orbit-5e1-original-drafts` (`56` gap mini-lessons + `56` Guided Qs):**
   - `ingest_pending_lessons`: `56` pending docs ingested (`+168` chunks); repeat pass: `0` added / `56` already current.
   - Local reindex (`--rehearse-reindex`): **`+338`** `offline/feature-hash/1-alias2/256` embeddings added while preserving all **`170`** legacy `offline/feature-hash/1/256` vectors.
   - `phase5e2-gap-q`: `1` batch, `56` imported (`Pending`, `Guided`); repeat pass: `0` imported / `56` already current.
2. **`orbit-10k-drafts` (`orbit10k-map-2`, `2,975` eligible P/C Guided candidates):**
   - `12` atomic batches (`≤ 250` rows each), **`2,975` imported** (`1,453` Physics + `1,522` Chemistry, **`0` Biology**).
   - Every single row enforced: `state='Pending'`, `purpose='Guided'`, `difficulty='Unknown'`, `verified=False`.
   - Repeat pass: `0` imported / `2,975` already current.
3. **`orbit-5e2-original-drafts` (`36` diverse original Guided Qs):**
   - `1` atomic batch, **`36` imported** (`12` P, `12` C, `12` B; `36` distinct new families).
   - Repeat pass: `already_imported`, `0` added.

## Integrity, Preservation & Isolation Verification

- **47/54 tables:** Exact SHA-256 unchanged (`auth_user`, `auth_permission`, `django_content_type`, `django_migrations`, `django_session`, `intelligence_mentorsession`, `study_attempt`, `study_mistake`, `study_profile`, `study_syllabusversion`, `study_syllabusnode`, `study_dependency`, etc.).
- **7/54 append-only tables (checked after gap + 10K pass):** PK-by-PK check confirmed **`0` mismatches** on every pre-existing row:
  - `intelligence_chunk`: `170 → 338 (+168)`
  - `intelligence_document`: `58 → 114 (+56)`
  - `intelligence_embedding`: `170 → 508 (+338)`
  - `study_academicsource`: `9 → 11 (+2)` (then `+1` `orbit-5e2-original-drafts` = `12`)
  - `study_importbatch`: `8 → 21 (+13)` (then `+1` `phase5e2-diverse-36.json` = `22`)
  - `study_question`: `593 → 3,624 (+3,031)` (then `+36` = `3,660`)
  - `study_question_secondary`: `0 → 802 (+802)`
- **Final DB file:** `8,216,576` B, mode `0600`, SHA-256 `8574a93dbb18ed1c313581282e63abf7ed5d522e2c387b873d8d292cbd421e5e`, `PRAGMA integrity_check = ok`, `0` FK errors.
- **Workspace isolation checks:**
  - `scope_docs("Reviewed") == []`
  - `scope_docs("Demo") == []`
  - Student `Reviewed` eligible Qs: **`0`**
  - Student `Demo` eligible Qs: **`24`** (original Demo set untouched)

## Recovery Procedure

To roll back to the pre-5E.2 state, stop the local server, copy `backups/pre-5e2-20261228-230649-IST/db.sqlite3` into a fresh staging path, verify `PRAGMA integrity_check = ok` and `0` FK errors, and atomically replace `db.sqlite3` with mode `0600`.
