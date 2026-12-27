# NEET Historical Intelligence Foundation (Phase 5D.3)

## Current Real Historical Inventory

- **Authorized historical NEET / AIPMT question papers:** **`0`** (rights pending — NTA archives are link-only; commercial coaching papers are strictly blocked).
- **Official answer keys ingested:** **`0`**.
- **Synthetic engineering fixtures (isolated in `.audit/content-staging/json-packs/synthetic/`):** `2` synthetic exams + `5` synthetic answer keys (`official`, `revised`, `dropped`), strictly stamped `data_origin="synthetic"`.

## Deterministic Analytics (`intelligence/exam_analytics.py`)

Supports chapter-prefix frequency, concept frequency, question-type distribution, difficulty estimate distribution, answer-key status distribution (`official`/`revised`/`dropped`/`multiple_accepted`), year-wise subject counts, exam structure changes, repeated concept patterns across years, top concept co-occurrence pairs, and syllabus-version change notes.

**Safety guarantees:**
- Never claims future NEET paper prediction.
- Sets `synthetic_warning=True` whenever any input has `data_origin="synthetic"`.
- Returns `status="no_data"` cleanly when zero authorized historical records exist.
- Never reconstructs restricted papers via paraphrasing.

## Phase 5D.4 Verified Timeline Update (28 December 2026)

- Populated **`23` real verified NEET UG & AIPMT examination metadata sessions (2010–2026)** in [NEET_HISTORICAL_ACQUISITION_MATRIX.csv](NEET_HISTORICAL_ACQUISITION_MATRIX.csv) and `.audit/content-staging/json-packs/historical-exams-verified-metadata.json` (`data_origin='official_reference'`).
- Key verified shifts recorded: **2010–2012** AIPMT Prelims (200 Q) + Mains (120 Q); **2013–2020** single-paper 180 Q / 180 min (incl. 2015 re-exam & 2016 Phase 1+2); **2021–2024** NTA 200 Q / 180 attempted / 200 min (Sec A+B); **2025–2026** reverted to 180 compulsory Q / 180 min / +4/−1/0 across 13 languages.
- **Strictly preserved:** `papers_acquired = 0`, `answer_keys_acquired = 0`, `parsed_question_count = 0` (`rights_status = metadata_only_paper_rights_pending`). Unknown paper codes & corrigenda counts left explicitly `unknown`.
