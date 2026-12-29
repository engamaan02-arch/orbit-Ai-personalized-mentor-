# Orbit NEET 2027 — Question Bank Quality Report (Read-Only Audit)

**Date:** 29 December 2026  
**Source:** Personal `db.sqlite3` (strictly `mode=ro`; `32` migrations, `11,247` rows, `0` new tables. Note: running local server updated session mtime/SHA-256 to `bcea491ad332138e238e08c9b97912cfaa2dda054d10dc3508bbeee43dd1d369`, exact same `24,289,280` B & academic row counts.)  
**Machine-readable artifact:** `.audit/journey/question_quality_report.json`

## Inventory Summary
| Metric | Count |
|---|---:|
| Total DB rows | `11,247` |
| Substantive non-stub `Pending` | **`11,167`** |
| Distinct non-stub families | **`2,092`** |
| Demo (unverified seed) | `24` |
| Preserved historical stubs (`p5e-gap-*`) | `56` |
| Specialist `Approved` | **`0`** |

| Subject | Substantive Pending | Distinct Families |
|---|---:|---:|
| Biology | `5,870` | `1,008` |
| Chemistry | `2,650` | `606` |
| Physics | `2,647` | `478` |

## Purpose Distribution (Pending)
- `Guided`: `10,657` (`95.4%`)
- `Practice`: `327`
- `Diagnostic`: `68`
- `Retention`: `59`
- `Retest`: `56`

## Provisional Difficulty Tiers (L1–L4)
- `L1` (Foundational): **`4,372`** (`39.2%`)
- `L2` (Standard NEET): **`5,766`** (`51.6%`)
- `L3` (Challenging): **`975`** (`8.7%`)
- `L4` (Multi-concept): **`54`** (`0.5%`)

## Question Type Distribution
- `conceptual`: `6,091`
- `numerical`: `2,687`
- `misconception_trap`: `2,230`
- `graph_diagram`: `73`
- `assertion_reason`: `31`
- `statement_based`: `27`
- `match_following`: `19`
- `process_sequence`: `9`

## Heuristic Quality Flags (`3,814` flagged items — `0` structural defects)
- `non_four_options`: **`0`**
- `duplicate_options`: **`0`**
- `blank_option`: **`0`**
- `bio_low_domain_signal`: `2,500` (heuristic vocabulary gap; requires specialist review)
- `chem_low_domain_signal`: `1,209`
- `phy_missing_units`: `91`
- `thin_explanation`: `30`
- `stem_too_short`: `1`

## Eligibility & Historical Benchmarking Status
- **Pending candidate eligibility:** `Guided learning` = `11,166`; `Foundation practice` = `395`.
- **Approved independent eligibility (Diagnostic / Standard / Retest / Retention / Mock):** **`0`** (blocked cleanly by specialist approval gate!).
- **Historical PYQ benchmarking:** **`blocked_zero_authorized_papers_and_keys`** (`33` verified metadata sessions 2005–2026; `0` acquired authorized question papers/official answer keys).
