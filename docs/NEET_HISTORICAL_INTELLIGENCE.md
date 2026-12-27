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
