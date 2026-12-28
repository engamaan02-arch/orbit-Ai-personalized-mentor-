# Academic Review Queue & Pilot Readiness

**Status:** **`0` Approved · `11,167` Pending non-stub questions · `uploader != reviewer` enforced.**  
**Do NOT auto-approve any record.** Qualified independent human review is required before enabling Reviewed student delivery.

## Priority Review Tiers

### Tier P0 — First Genuine Academic Pilot (`ohm`, `mole`, `cell`)
- Existing reviewer packets in `.audit/phase5e4/reviewer_packets/{ohm,mole,cell}.json`.
- Minimum scope: verify 3 concepts, prerequisite edges, supporting docs, and initial Diagnostic + Guided + Retest question families.

### Tier P1 — High-Rigour Original Authored Packs (`1,995` Q · `1,993` families)
- `orbit-master-2026-drafts` (`1,204` Q):
  - Biology (`bio2` `315` + `bio3` `267` + `bio4` `55` = `637` Q)
  - Chemistry (`mx-chem` `357` Q)
  - Physics (`mx-phy` `210` Q)
- `orbit-original-drafts` (`710` Q, incl. `bio1` `150` Q with real verified URLs).
- `orbit-5e2-original-drafts` (`36` Q) + `orbit-5e3-original-drafts` (`36` Q) + `pilot-candidates` (`9` Q).

### Tier P2 — Recovered Orbit 10K Archive (`9,172` Q · `106` families)
- Sample-verify 10–15% per family + verify all `33` `supported_with_qualification` Biology claims in [BIOLOGY_CLAIM_VERIFICATION_REPORT.md](BIOLOGY_CLAIM_VERIFICATION_REPORT.md).
- Physics: `2,212` Q (`39` + `16` families, all numericals Python-verified).
- Chemistry: `2,078` Q (`30` + `10` families, all numericals Python-verified).
- Biology: `4,882` Q (`25` honest families, `60` outdated *Gonyaulax* + `58` unmapped excluded).

### Tier P3 — Remaining Quarantined Items (`828` total — NOT imported)
- **Biology (`118`):** `60` *Gonyaulax* (`orb10-b01.9` taxonomic revision) + `58` missing canonical DB concept mapping.
- **Physics (`288`) & Chemistry (`422`):** `350` KG-gap numericals + `56` unmapped/ambiguous + `304` empty-mapping items. Unlockable only if owner separately authorizes adding the 7 clean KG gap nodes (`p2-5`, `p3-5`, `p5-6`, `p7-9`, `c2-7`, `c7-7`, `c18-4`).
