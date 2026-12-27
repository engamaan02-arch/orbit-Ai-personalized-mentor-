# Phase 5D — NEET Academic Knowledge Base & Bulk Content Population Plan

**Status:** Phase 5D.1 source research, rights matrix, local staging, and disposable syllabus rehearsals **complete** (see [PHASE_5D1_HANDOFF.md](PHASE_5D1_HANDOFF.md)). **Zero persistent imports, zero downloads of restricted textbooks, and zero academic approvals performed.**  
**Date:** 28 December 2026  
**Budget constraint:** **₹0** (no paid banks, no paid APIs, no commercial scraping).

---

## 1. Exact Current Inventory (Verified Read-Only, Both Persistent DBs)

| Category | Personal `db.sqlite3` | Supabase dev (`orbit`) | Notes |
| --- | ---: | ---: | --- |
| Demo questions (unverified) | 24 | 24 | `ohm`, `mole`, `cell` — 2 each for Diagnostic, Guided, Retest, Retention |
| Pending / Approved questions | 0 / 0 | 0 / 0 | Zero real NEET questions |
| Question families | 24 (Demo only) | 24 (Demo only) | Zero Reviewed families |
| Academic sources / PYQ sources | 1 (`orbit-demo`) / 0 | 1 (`orbit-demo`) / 0 | No rights-cleared external sources |
| Syllabus versions / units / topics | 0 / 0 / 0 | 0 / 0 / 0 | Provisional 2026 NMC preview exists only in ignored `.audit/` |
| Concepts (objectives) | 3 (1 Phy, 1 Chem, 1 Bio) | 3 | `ohm`, `mole`, `cell` only |
| Reviewed placements / dependencies | 0 / 0 | 0 / 0 | All mapping gates closed |
| Learning resources | 0 | 0 | Zero permitted resource links |
| Imported / Reviewed documents | 0 / 0 | 0 / 0 | Zero lesson corpus |
| Document chunks / embeddings | 0 / 0 | 0 / 0 | RAG returns `insufficient` in `Reviewed` |

### Why the same Demo questions keep repeating
The personal database contains **only 24 unverified Demo questions across 3 concepts** (2 items per purpose per concept: `Diagnostic`, `Guided`, `Retest`, `Retention`). Once a student answers 1–2 items for a concept, Orbit's `fresh_family` independence rule prevents reusing exposed items as independent evidence — leaving the UI cycling through the same tiny pool or showing shortages.

---

## 2. Reusable Existing Infrastructure vs Gaps

| Area | Already built & ready (reuse) | Missing for bulk population (Phase 5D) |
| --- | --- | --- |
| Syllabus import | `study/syllabus.py`, `manage.py import_syllabus`, `/map/` & staff review | Official verified **2027** NEET syllabus notice crosswalk (2026 map is provisional) |
| Question import | `study/imports.py` (CSV/JSON `<= 1 MB`, `1–1000` rows, dry-run, dedup, `ImportBatch`), `manage.py import_questions`, `/admin/study/question/import/` | Bulk multi-file CLI manifest orchestrator for chapter packs; verified rights-cleared CSV/JSON packs |
| Content screening | `study/validation.py`, `intelligence/qi_screening.py`, `intelligence/qi_family.py` | Expanded Physics/Chemistry/Biology validators & specialist Hindi/Hinglish glossary table |
| Lesson docs & RAG | `intelligence/documents.py` (`pdf_worker.py`, UTF-8 `.md`/`.txt`/`.pdf` `<= 1 MB`, `<= 50` pages, dual review), `retrieval.py`, `pgvector 0.8.2` | CLI batch doc ingestion helper (with dry-run checksum manifest); real reviewed lesson docs |
| Review workflow | `study.content.decide()`, `/admin/study/question/<id>/review/`, `/qi/` staff review | Active personal **staff + independent reviewer accounts** (personal DB currently has `0` staff accounts!) |
| Coverage tracking | `/admin/study/question/coverage/`, `docs/ACADEMIC_COVERAGE.csv` | Chapter-wise P0/P1/P2 readiness rollup script |

---

## 3. Source Categories & Rights Verification Workflow

| Category | Permitted use rule | Automated check? | Human check required |
| --- | --- | --- | --- |
| Official NEET syllabus PDF | Reference locator & unit mapping | Checksum & unit-ID extraction | Confirm 2027 official notice applicability |
| Official PYQs & official answer keys | Only if explicitly permitted for storage/use | Structural parse, key/version lineage | **Mandatory** rights check + provenance date (`AcademicSource`) |
| NCERT text / excerpts | **Do NOT assume unrestricted redistribution.** Verify current NCERT terms before copying verbatim; prefer concise original summaries with page citations | Chunking, citation tracking | **Mandatory** copyright/permission check |
| Original teacher-authored notes & MCQs | Highest-clarity rights (`category="Original"`) | Validation, screening, dedup | Independent second-reviewer sign-off |
| Authorized open-license material (e.g., CC-BY / CC0 verified per source) | Verify exact license + attribution obligation | Metadata & checksum | Record exact license URL + date |
| Commercial coaching sheets / restricted banks | **STRICTLY FORBIDDEN** without written license | Source flag block (`can_import=False`) | Reject |

---

## 4. Automated Ingestion vs Manual Review Split

### Can be automated safely (Phase 5D engineering)
- Manifest-driven batch dry-run for syllabus (`import_syllabus`), lesson docs (`ingest`), and question CSV/JSON (`import_questions`).
- UTF-8/PDF text extraction (`pdf_worker.py`), Markdown heading preservation, paragraph chunking, SHA-256 deduplication.
- Mathematical TeX delimiter checks (`math.js` / `study.validation`), simple equation atom/charge balance (`qi_screening.py`).
- Exact/reordered duplicate (`fingerprint`), numeric-variant (`shape`), and local 256-dim feature-hash similarity (`>= 0.85`).
- Local feature-hash embedding generation & JSONB / `orbit_vector` `pgvector 0.8.2` indexing (**₹0 cost**).
- Coverage matrix generation (missing families per concept/purpose).

### MUST remain human / owner / specialist
- Confirming legal rights & recording `AcademicSource.verified=True` + `checked` date.
- Verifying official 2027 NEET syllabus changes against the provisional 2026 map.
- Solving each question independently and verifying answer key + explanation + distractor plausibility.
- Approving `intelligence.Document` (`uploader != reviewer`) and `study.Question` (`review_question`).
- Hindi / Hinglish scientific terminology QA.
- Approving permitted external learning resource URLs.

---

## 5. Phased Rollout Strategy

### Stage 5D.1 — P0 Vertical Slice (Minimum Useful Reviewed Pilot)
- **Scope:** `ohm` (Physics), `mole` (Chemistry), `cell` (Biology) — exact targets from `CONTENT_ACQUISITION_PLAN.md`:
  - **33 distinct question families** (`11` per concept: `3` Diagnostic, `1` Guided, `1` Practice, `1` Mixed, `2` Retest, `3` Retention).
  - **3 reviewed learning resources** (`1` per concept).
  - **3–6 dual-reviewed lesson documents** (`intelligence.Document`, 1–2 per concept, zero bank overlap) for Mentor + RAG testing.
  - **5 adjacent P0 prerequisite edges** reviewed (`p12-1→ohm`, `ohm→p12-3`, `c1-1→mole`, `mole→c1-4`, `cell→b3-3`).
- **Acceptance gate:** Student completes full Diagnostic → Mistake → Guided → Retest → Retention + Mentor cycle in **`Reviewed`** workspace with zero repeats from the Demo pool.

### Stage 5D.2 — High-Yield Chapter Expansion (Class 11 & 12)
- Expand chapter-by-chapter in small verified packs (e.g., 5–10 chapters per sprint, starting with high-weightage Physics Mechanics/Electricity, Chemistry Physical/Organic foundations, Biology Cell/Genetics/Human Physiology).
- Re-use the 265 existing concept IDs from the provisional 2026 map (`reuse=yes` after specialist verification); add missing concepts (relative velocity, rolling friction, chromatography, etc.) via a new `SyllabusVersion` (never mutating historical versions).
- Keep `Mock`/`Simulation` holdout families strictly disjoint from `Practice`/`Diagnostic`/`Retest`/`Retention`.

### Stage 5D.3 — Optional Hindi/Hinglish Parallel Pack
- Add specialist-verified glossary entries + Hindi/Hinglish question variants linked to the **same `family`** so cross-language repeats never inflate independent mastery.

---

## 6. Storage, Embedding & Effort Estimates (₹0 Budget)

- **Storage footprint (rough planning estimate):**
  - 1,000 reviewed MCQs (`study_question`): `~2–4 MB` JSON/text.
  - 500 reviewed lesson chunks + 256-dim vectors: `~1–2 MB` JSONB / `~0.5 MB` native `vector(256)` (`1,032` bytes/vector measured on pgvector `0.8.2`).
  - Well within Supabase Free (`500 MB` database limit); avoid uploading bulky raw PDFs into PostgreSQL.
- **Embedding cost:** **₹0** (local deterministic `offline/feature-hash/1/256`; no remote embedding API).
- **Effort split (indicative, uncalibrated):**
  - Bulk manifest/CLI tooling & automated checks: **~1–2 engineering sessions**.
  - P0 pilot human authoring/verification (`33` families + `3` resources + `3–6` lesson docs + rights log): **~6–10 focused human review hours**.
  - Full NEET syllabus scale (hundreds of chapters / thousands of families): **multi-month incremental curation** — do NOT block early P0 testing on full-syllabus completion!

---

## 7. Implementation Checkpoints & Blockers

1. **5D.0 (Now):** Inventory & blueprint complete.
2. **5D.1 (Needs owner approval + rights-cleared inputs):** Provision separate personal staff + reviewer accounts, add batch manifest dry-run CLI (optional helper), import provisional/verified syllabus version.
3. **5D.2:** Ingest & dual-review P0 lesson docs (`ohm`, `mole`, `cell` + 0–3 adjacent concepts), index locally.
4. **5D.3:** Import & independently approve the 33 P0 question families + 3 resources, then run student pilot acceptance.
5. **5D.4+:** Incremental chapter-wise expansion.

**Current blockers:** Zero rights-cleared external sources logged, `0` staff/reviewer accounts in personal DB, official 2027 NEET syllabus notice unverified, commercial/copyright restrictions on textbooks/coaching material, and zero specialist sign-offs yet.
