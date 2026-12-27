# Phase 5D.4 Handoff — Large-Scale Academic Content Expansion & Historical Data Acquisition

**Date:** 28 December 2026  
**Status:** **Complete (₹0 spend, zero external AI calls, zero academic approvals, zero Supabase changes, zero commits/pushes).**  
**Major milestones achieved:** Owner-created `orbit_uploader` + `orbit_reviewer` verified; **`36` Pending docs + `124` chunks + `124` local embeddings persisted in personal `db.sqlite3`**; **`513` Pending MCQs (`506` distinct families, `0` fingerprint/shape duplicates)**; **`209/265` objectives covered (`78.9%`)**; **`90` formulas + `65` misconceptions + `265` concept records**; **`23` verified NEET/AIPMT historical metadata sessions (2010–2026)**; **`100`-query retrieval benchmark (`92.2%` top-1, `95.6%` top-5, `10/10` off-topic rejected)**; **fresh dual-backend `103/103` SQLite + `103/103` PostgreSQL 17.12 regression passed.**

## Personal SQLite State (`db.sqlite3`, mode `0600`)

- **Pre-5D.4 backup:** `backups/pre-5d4-20261228-021130-IST/db.sqlite3` (`1,376,256` bytes, SHA-256 `c56824207ade8d371ecafce6732c3ebecc556efbe04ac85b0ed7787975dcd019`).
- **Post-5D.4 size:** `2,260,992` bytes (`~2.26 MB`), `PRAGMA integrity_check = ok`, **`0` FK errors**, `32` migrations, `54` tables.
- **Historical preservation:** **`13/13` pre-existing tables exact SHA-256 match** (incl. `auth_user` 4 rows, `study_attempt` 5, `study_mistake` 2, `intelligence_mentorsession` 1, `study_syllabusnode` 467, `study_dependency` 14, `study_academicsource` 9).
- **Staff accounts (owner-created, least privilege verified):**
  - `orbit_uploader`: `is_staff=True`, `is_superuser=False`, group `content_uploader` (`add_doc=True`, `rev_doc=False`, `add_emb=True`).
  - `orbit_reviewer`: `is_staff=True`, `is_superuser=False`, group `academic_reviewer` (`add_doc=False`, `rev_doc=True`, `add_emb=False`).
  - `student` & `demo`: untouched `is_staff=False`.
- **Persisted academic knowledge:**
  - `Document`: **`36` Pending / `0` Approved** (`scope_docs('Reviewed') == []`, `scope_docs('Demo') == []`)
  - `Chunk`: **`124`**
  - `Embedding`: **`124`** (`offline/feature-hash/1/256`, **₹0**)
  - `Question`: **`537` total** = **`24` Demo (untouched) + `513` Pending + `0` Approved**
    - Physics: `173` Pending / `170` families / `81` concepts
    - Chemistry: `169` Pending / `168` families / `77` concepts
    - Biology: `171` Pending / `168` families / `51` concepts
    - Dedup: **`537/537` unique fingerprints, `537/537` unique shapes (`0` dup groups)**
- **Screening (`513` Pending Qs):** **`235 Passed`, `278 Warnings`, `0 Errors`** (`bio_unsupported_claim`: `96` [chapters beyond current `36` docs], `explanation_alignment`: `89`, `chem_manual_review`: `70`, `phy_manual_review`: `52`, `answer_length_bias`: `19`).

## Structured JSON Packs (`.audit/content-staging/`, `4.67 MB`)

- `json-packs/historical-exams-verified-metadata.json` (`23` real NEET/AIPMT sessions, 2010–2026) + [NEET_HISTORICAL_ACQUISITION_MATRIX.csv](NEET_HISTORICAL_ACQUISITION_MATRIX.csv)
- `json-packs/formulas-complete.json` (`90` records with SI units, dimensions, validity conditions, examples)
- `json-packs/misconceptions-complete.json` (`65` pedagogically plausible records — NOT empirical student data)
- `json-packs/concepts-all-265.json` (`265` records covering the entire provisional syllabus)
- `questions/batch-{phy,chem,bio}-5d4-pending.json` (`132` + `128` + `130` = `390` new Pending MCQs)

## Fresh Dual-Backend Acceptance

- **SQLite (`manage.py test`):** **`103/103`** (`2.670 s`)
- **PostgreSQL 17.12 (`127.0.0.1:55432`, stopped cleanly):** **`103/103`** (`4.566 s`)
- **100-query retrieval benchmark:** **`83/90` Top-1 (`92.2%`), `86/90` Top-5 (`95.6%`), `10/10` off-topic rejected, `12.13 ms` avg, `20.9` avg SQL** ([ACADEMIC_RETRIEVAL_EVALUATION.md](ACADEMIC_RETRIEVAL_EVALUATION.md))

## Remaining Gaps for Phase 5E

1. **Academic review:** `0` approved questions, `0` approved docs, `0` reviewed edges, `0` approved resources.
2. **Coverage depth:** `33/265` objectives are `Substantive draft (doc+Q)`, `176/265` are `Partial draft (Q or doc)`, `56/265` remain uncovered (`ACADEMIC_COVERAGE.csv`). Add more original chapter lessons to reduce `bio_unsupported_claim` (`96`).
3. **Historical papers & keys:** `23` metadata sessions verified, **`0` authorized question-paper PDFs & `0` official answer keys acquired** (rights pending).
4. **Question scale:** `513` Pending → continue resumable chapter batches toward `2,000` and `10,000+`.
5. **Local multilingual dense embeddings:** Evaluate optional `all-MiniLM-L6-v2` / `bge-small-en-v1.5` (requires explicit owner download approval) to fix typo recall (`1/3`).
