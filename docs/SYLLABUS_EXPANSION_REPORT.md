# Syllabus Knowledge Expansion Report (Phase 5E.2)

**Canonical live inventory:** `docs/ACADEMIC_COVERAGE.csv` (regenerated live from post-import `db.sqlite3` + updated JSON packs)  
**Syllabus version:** `nmc-2026-map2` (provisional 2026 reference — official **NEET UG 2027** syllabus remains unpublished as of 28 December 2026)

## Coverage Tiers Across All `265` Objectives

| Coverage Tier | Pre-5E.2 | Post-5E.2 | Notes |
|---|---:|---:|---|
| `substantive_draft_doc_and_authored_q` | `55` | **`111`** | Pending lesson doc **AND** non-stub authored Pending Q |
| `partial_draft` | `154` | **`154`** | Non-stub authored Pending Q, missing dedicated full lesson doc |
| `stub_only` | `56` | **`0`** | All `56` `p5e-gap-*` stubs superseded by real mini-lessons + Guided Qs (stubs retained for provenance) |
| `uncovered` | `0` | **`0`** | Zero completely empty objectives |
| **`Approved` objectives** | **`0`** | **`0`** | Zero independent academic approvals granted |

*(Note: `Pending` Orbit 10K Guided coverage is tracked in its own `pending_orbit10k_guided_q` column and NEVER inflates `substantive_draft_doc_and_authored_q`!)*

## Per-Subject Breakdown (Live Personal `db.sqlite3`)

| Subject | Objectives | With Pending Doc | With Non-Stub Q | With 10K Guided Q | Authored Non-Stub Q | Preserved Stub Q | Orbit 10K Guided Q | Total Pending Q | Formulas | Misconceptions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Physics | `109` | `49` | `109` | `74` | `213` | `28` | `1,453` | `1,694` | `81` | `37` |
| Chemistry | `99` | `43` | `99` | `42` | `203` | `22` | `1,522` | `1,747` | `31` | `28` |
| Biology | `57` | `19` | `57` | `0` | `189` | `6` | `0` | `195` | `8` | `27` |
| **Total** | **`265`** | **`111`** | **`265`** | **`116`** | **`605`** | **`56`** | **`2,975`** | **`3,636`** | **`120`** | **`92`** |

## Remaining Honest Gaps

- **`154 / 265`** objectives still lack a full standalone lesson document (`60` Physics, `56` Chemistry, `38` Biology) — though all `154` have at least one non-stub authored Pending Q.
- **`0 / 265`** objectives have independently approved (`Reviewed`) content.
- **Misconceptions:** `92` records in `misconceptions-phase5e2.json` (`+27` added in Phase 5E.2 across Physics, Chemistry, Biology — explicitly tagged `pedagogical_plausible_not_empirical`).
- **Diagrams:** Zero rights-cleared reviewed diagrams bundled.
