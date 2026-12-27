# Academic Content Acquisition Toolkit (Phase 5C)

**Status:** Toolkit ready for independent human execution. **Zero content approved, zero scraping authorized.**

## Minimum pilot targets (preserved from `CONTENT_ACQUISITION_PLAN.md`)

| Concept | Diagnostic | Guided | Practice | Mixed | Retest | Retention | Total distinct families | Learning resources |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ohm` (Physics) | 3 | 1 | 1 | 1 | 2 | 3 | **11** | **1** |
| `mole` (Chemistry) | 3 | 1 | 1 | 1 | 2 | 3 | **11** | **1** |
| `cell` (Biology) | 3 | 1 | 1 | 1 | 2 | 3 | **11** | **1** |
| **Total P0 pilot** | **9** | **3** | **3** | **3** | **6** | **9** | **33** | **3** |

Mentor-only pilot minimum: **3–6 independently reviewed priority concepts**, each with 1–2 dual-reviewed rights-cleared lesson documents (`uploader != reviewer`, zero question-bank answer leakage).

## Required checklists & templates

1. **Source inventory & rights checklist** (existing `study.AcademicSource`):
   - Document name, provider, edition, year, syllabus version, URL/origin, explicit permission proof (`can_import`, `can_store`, `can_redistribute`, `verified`, `checked` date).
   - Never assume publicly accessible PDFs or commercial coaching sheets are redistributable.
2. **Syllabus verification checklist** (existing `SYLLABUS_SOURCES.md` & `ACADEMIC_REVIEW_CHECKLIST.md`):
   - Confirm unit/topic crosswalk against official applicable NEET 2027 notice once published (2026 map remains provisional).
   - Resolve P0 edge disputes (`p12-1 → ohm`, `ohm → p12-3`, `c1-1 → mole`, `mole → c1-4`, `cell → b3-3`).
3. **Lesson document template** (`intelligence.Document`, Markdown/UTF-8):
   - Fields: `code`, `source`, `concept`, `title`, `topic`, `headings`, `definition`, `governing relation + SI units`, `common misconceptions`, `non-bank worked example`.
   - Zero overlap with question-bank stems or keys.
4. **Question candidate template** (CSV/JSON — reuse [examples/retention_candidates.csv](../examples/retention_candidates.csv) and `examples/template.json`):
   - Required: `code`, `family`, `concept`, `reference`, `source`, `purpose`, `difficulty`, `language`, `stem`, `a`, `b`, `c`, `d`, `answer`, `explanation`.
   - Optional: `steps`, `secondary`, `prerequisites`, `skill`, `seconds`, `notation`, `diagram`, `reserved`, `shuffle_safe`.
5. **Question family tracking:** Group numerical variants and paraphrases under one `family` slug; keep `Diagnostic`, `Guided`, `Retest`, `Retention`, and `Mock` families disjoint.
6. **Reviewer decision template:** `reviewer_id` (≠ author), `date`, `decision` (`Eligible for import` / `Revision requested` / `Rejected`), `independent_solution_verified`, `rights_verified`, `citation_verified`, `leakage_checked`, `notes`.
7. **Hindi / Hinglish terminology QA checklist:**
   - Standard SI units preserved unchanged (`V`, `A`, `Ω`, `mol`, `g/mol`, `M`).
   - Verified scientific term pairs (e.g., potential difference ↔ विभवांतर, current ↔ विद्युत धारा, cell organelle ↔ कोशिकांग).
   - Specialist sign-off required before student delivery.
8. **Coverage reporting:** Use `/admin/study/question/coverage/` (`study.bank_views.coverage`) and `/qi/` staff dashboard. See [PHASE_5D_CONTENT_POPULATION_PLAN.md](PHASE_5D_CONTENT_POPULATION_PLAN.md) and [PHASE_5D1_HANDOFF.md](PHASE_5D1_HANDOFF.md) (plus [CONTENT_RIGHTS_MATRIX.md](CONTENT_RIGHTS_MATRIX.md), [NCERT_ACQUISITION_PLAN.md](NCERT_ACQUISITION_PLAN.md), [PYQ_ACQUISITION_PLAN.md](PYQ_ACQUISITION_PLAN.md), [ACADEMIC_REVIEW_WORKFLOW.md](ACADEMIC_REVIEW_WORKFLOW.md)).

## Phase 5D.2 Actual Population Snapshot (28 December 2026)

- Personal `db.sqlite3` backed up (`backups/pre-5d2-20261228-015042-IST/db.sqlite3`) and populated with provisional `nmc-2026-map2` syllabus (`3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts, `14` candidate edges), `9` `AcademicSource` records (`verified=False`), and **`78` Pending original draft questions** (`71` distinct families; P0 `ohm`/`mole`/`cell`: `42` Qs / `35` independent families; `36` priority chapter expansion Qs). **`0` Approved.**
- Local ignored staging (`.audit/content-staging/`, `3.47 MB`): `21` original Orbit lesson docs (`6` P0 EN+Hinglish + `15` priority chapter summaries), `94` chunks, `94` local `offline/feature-hash/1/256` embeddings (`₹0`), `1` formula sheet, `4` consolidated review packets, and `3` AI-excluded OpenStax 2e reference chapters (`2.27 MB` with preface license snapshots).
- Details & next steps: [PHASE_5D2_HANDOFF.md](PHASE_5D2_HANDOFF.md).
