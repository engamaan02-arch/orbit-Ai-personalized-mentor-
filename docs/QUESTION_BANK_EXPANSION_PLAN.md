# 10,000-Question Expansion Plan (Coverage-Driven)

Machine-readable manifest: `.audit/content-staging/json-packs/question-bank-10k-allocation.json` (sum across all `265` objectives = **`10,000`** target slots).

## Allocation Rule (No Fabricated Historical Weightage)

Because zero authorized historical NEET/AIPMT weightage datasets are currently ingested, slots use a **transparent uniform coverage baseline** (`37–38` questions per objective across `265` objectives), divided by learning purpose:

- **Diagnostic:** ~`12%` (min 3/objective)
- **Guided:** ~`8%` (min 2/objective)
- **Practice:** ~`38%` (remaining share)
- **Retest:** ~`12%` (min 3/objective)
- **Retention:** ~`15%` (min 3/objective)
- **Mock / Reserved:** ~`15%` (min 3/objective, disjoint families)

## Current Real Progress (28 December 2026)

| Metric | Current Real Count | Target |
| --- | ---: | ---: |
| Pending draft questions (`db.sqlite3`) | **`123`** (`116` distinct families) | `10,000` (long-term) |
| Approved questions (`db.sqlite3`) | **`0`** | Independent specialist sign-off required |
| Covered syllabus objectives (lesson or Q) | **`70` / `265`** | `265` / `265` |
| Staged original lesson documents | **`36`** (`124` chunks & embeddings) | Chapter-wise complete coverage |
| Formula / Misconception records | **`22` / `21`** | Expand alongside each chapter |

Every future batch must pass `academic_schema.verify_pack()`, `qi_screening.screen_candidate()`, duplicate/family checks (`fingerprint`, `shape`, cosine `< 0.85`), and `study.imports.preview()` before `Pending` import.
