# Phase 5D.3 Handoff — Academic Knowledge Engine & Scalable JSON Content Foundation

**Date:** 28 December 2026  
**Status:** **Provenance fix, canonical JSON schema (`v1.0`), 12-tool AI contract, deterministic historical analytics, bilingual/formula retrieval, interactive staff setup CLI, pending lesson CLI, 13 verified JSON packs, 36 original lessons (124 chunks & local embeddings), 70 covered objectives, and 123 Pending MCQs complete.** **Zero migrations required (`32` migrations / `54` tables), zero academic approvals, zero external AI calls, ₹0 spend, zero commits/pushes, Supabase unchanged.**

## Verified State

- **Pre-5D.3 backup:** `backups/pre-5d3-20261228-020129-IST/db.sqlite3` (`1,323,008` bytes, SHA-256 `0e0ff1f1cfc19f950622f3b4e4065e1c6c744916208560ea3ae589369edf9caa`).
- **Personal `db.sqlite3` (`1,376,256` bytes, mode `0600`):** `PRAGMA integrity_check = ok`, `0` FK errors, `13/13` pre-existing tables **EXACT SHA-256 MATCH** (`auth_user`, `auth_permission`, `django_content_type`, `django_migrations`, `django_session`, `intelligence_mentorsession`, `study_attempt`, `study_mistake`, `study_profile`, `study_syllabusversion`, `study_syllabusnode`, `study_dependency`, `study_academicsource`).
- **Staff groups configured (no users elevated, no passwords created):** `content_uploader` (`11` perms), `academic_reviewer` (`7` perms). Interactive command ready: `manage.py setup_academic_staff`.
- **Questions in DB (`147` total):** `24` Demo (untouched) + **`123` Pending (`116` distinct families)** (`41` Bio / `38` fam, `41` Chem / `40` fam, `41` Phy / `38` fam) + **`0` Approved**.
- **Screening (`123` Pending):** **`77 Passed`, `46 Warnings`, `0 Failed`** (`22` `phy_manual_review`, `22` `chem_manual_review`, `1` `bio_unsupported_claim`, `1` `explanation_alignment` — down from `7`!).
- **Staged JSON Packs (`.audit/content-staging/json-packs/`, `333,741` bytes, `13/13` round-trip verified):**
  - `syllabus-nmc-2026.json` (`1`), `sources-registry-9.json` (`9`), `concept-relations-14.json` (`14`), `formulas-22.json` (`22`), `misconceptions-21.json` (`21`), `concepts-covered.json` (`70`), `lessons-36.json` (`36` docs, `124` chunks & local embeddings), `questions-123-pending.json` (`123`), `historical-exams-template.json` (`0`), `answer-keys-template.json` (`0`), `question-bank-10k-allocation.json` (`265` objectives → `10,000` uniform baseline slots), plus isolated `synthetic/` exam fixtures (`data_origin='synthetic'`).
- **Staging total:** `3,960,473` bytes (`85` checksummed files in `manifests/checksums.json`).
- **Personal `Document`/`Chunk`/`Embedding` rows:** **`0`** (personal DB still has `0` staff accounts; `ingest_pending_lessons` verified end-to-end on disposable copy: **`36/36` docs incl. `ohm`/`mole`/`cell`, `124` chunks, `124` embeddings, `9/10` exact top-1 / `10/10` concept-level hit, `21.87 ms` avg, `18.3` SQL queries avg**).

## Tests & Checks

- **Ruff (`check` + `format --check`):** Clean across all 10 added/edited Python files.
- **Django regression (disposable SQLite):** **`103/103`** passed in `3.033 s` (`intelligence.test_phase5d3`, `intelligence.tests`, `intelligence.test_mentor`, `intelligence.test_qi`, `study.test_content`, `study.test_graph`, `study.test_database`).
- **Note:** Overlapping focused suites — do NOT add to historical `608/608` dual-backend total.

## Remaining Owner Actions (Phase 5D.4)

1. Run interactively to create separate least-privilege staff accounts:
   - `ORBIT_ENV=local ORBIT_DB=sqlite ORBIT_AI_MODE=off ORBIT_AI_STOP=1 .venv/bin/python manage.py setup_academic_staff --role uploader --username orbit_uploader`
   - `ORBIT_ENV=local ORBIT_DB=sqlite ORBIT_AI_MODE=off ORBIT_AI_STOP=1 .venv/bin/python manage.py setup_academic_staff --role reviewer --username orbit_reviewer`
2. Run `.venv/bin/python manage.py ingest_pending_lessons .audit/content-staging/json-packs/lessons-36.json --uploader orbit_uploader` to persist the `36` original docs as `Pending` in personal SQLite.
3. Have an independent specialist review the packets (`123` Pending Qs, `36` lessons, `14` edges, `22` formulas, `21` misconceptions, Hindi/Hinglish glossary).
4. Continue chapter-wise expansion from `70/265` covered objectives toward `265/265` and the `10,000`-question target; verify official NEET UG 2027 syllabus when published.
