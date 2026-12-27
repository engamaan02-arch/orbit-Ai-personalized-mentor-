# PYQ Acquisition Strategy (Phase 5D.1)

## Official Sources Discovered

- **NTA Downloads:** `https://nta.gov.in/Downloads` (select NEET UG)
- **NEET UG Portal Archive:** `https://neet.nta.nic.in/` (Archive → past papers & final answer key notifications)

## Rights & Ingestion Status

- **Current status:** `discovered_rights_pending` — **0 PYQ papers downloaded or imported.**
- Public availability on NTA portals does **not** automatically grant app redistribution or commercial republication rights. Confirm explicit reproduction/storage terms per information bulletin before ingesting any official paper text.

## Year-wise Tracking Schema (for future authorized intake)

Record for every authorized paper:
`exam_year`, `paper_code`, `language` (English/Hindi/regional), `official_paper_url`, `official_paper_sha256`, `provisional_key_url`, `final_key_url`, `corrigenda_notes`, `dropped_questions`, `multiple_accepted_answers`, `rights_evidence`, `verified_date`.

## Quality & Engine Integration Rules

1. Prefer **official final answer keys + corrigenda** over third-party coaching solutions.
2. Dropped or multi-key questions must preserve versioned metadata and use Orbit's `study.regrade` / `invalid=True` ledger if a key later changes.
3. Reserve full official papers in `study.Question(reserved=True, purpose="Mock")` so independent mock scores stay uncontaminated by practice exposure.
4. Keep **zero** commercial coaching question banks or scraped exam-prep portals in the pipeline.
