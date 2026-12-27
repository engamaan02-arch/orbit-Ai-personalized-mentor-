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
8. **Coverage reporting:** Use `/admin/study/question/coverage/` (`study.bank_views.coverage`) and `/qi/` staff dashboard.
