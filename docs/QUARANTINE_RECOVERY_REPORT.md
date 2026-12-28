# Orbit 10K Quarantine Recovery Report (Phase 5E.2)

**Screening version:** `orbit10k-map-2` (upgraded from `orbit10k-map-1`)  
**Total screened candidates:** `10,000` (`100%` structurally valid, `0` exact duplicates, `0` code collisions, `0` overlap with prior authored bank)

## Recovery Summary (Before vs After)

| Subject | Total | Eligible (`map-1`) | Eligible (`map-2`) | Recovered | Quarantined (`map-2`) |
|---|---:|---:|---:|---:|---:|
| Physics | `2,500` | `1,403` | **`1,453`** | **`+50`** | `1,047` |
| Chemistry | `2,500` | `1,322` | **`1,522`** | **`+200`** | `978` |
| Biology | `5,000` | `0` | **`0`** | **`0`** | `5,000` |
| **Total** | **`10,000`** | **`2,725`** | **`2,975`** | **`+250`** | **`7,025`** |

## Exact Quarantine Breakdown (`7,025` Remaining)

### Physics (`1,047` Quarantined)
- `missing_citation`: `1,047`
- `mapping_review_required`: `1,047`
- `phy_manual_review`: `734`
- Root cause: unresolved medium/unmapped/ambiguous concept mappings (e.g. `n03` free fall vs `p2-4` UCM, `n04` `F=ma`, `n11` `I=MR²`, `n14` `Q=mcΔT`, `n19` `F=qE`).

### Chemistry (`978` Quarantined)
- `missing_citation`: `978`
- `mapping_review_required`: `978`
- `chem_manual_review`: `702`
- `answer_length_bias`: `1`
- Root cause: unresolved medium/unmapped/ambiguous concept mappings (e.g. `n34` `He+H` electrons, `n42` `Kc`, `n44` `Q=It`, `n46` Ag deposited, `c18.5/6/7` strict same-unit rule).

### Biology (`5,000` Quarantined)
- `bio_missing_evidence`: `5,000`
- `missing_citation`: `5,000`
- `independent_source_evidence_required`: `5,000`
- Policy: **Zero** Biology items were removed from quarantine because AI-generated explanations are **never** accepted as independent evidence for AI-generated questions. See [BIOLOGY_EVIDENCE_REPORT.md](BIOLOGY_EVIDENCE_REPORT.md).

## Quality & Bias Signals Across All `10,000`

- Numerical verification: **`2,500 / 2,500`** independently verified.
- Association consistency: **`7,500 / 7,500`** consistent.
- Answer position balance: `A=2,543`, `B=2,478`, `C=2,493`, `D=2,486`.
- `answer_length_bias`: `3` flagged across entire `10,000` (`1` quarantined Chemistry).
- Near-shape template variants: `2,483` (`similarity_clusters=7,020`, `cluster_variants=2,980`).
- **Original content preserved:** Zero quarantined records were deleted or silently weakened. All `7,025` remain preserved in `.audit/content-staging/orbit10k/` and `.audit/phase5e2/reports/screening.json`.
