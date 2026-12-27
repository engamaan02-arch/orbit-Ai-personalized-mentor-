# NEET Syllabus Verification (Phase 5D.1)

**Verified date:** 28 December 2026

## NEET UG 2027 Official Syllabus Status

- **Published?** **NO** — As of 28 December 2026, neither NMC (`nmc.org.in`) nor NTA (`neet.nta.nic.in`) has released a separate updated syllabus notification specifically for NEET UG 2027.
- **Action:** Continue using the latest verified official **NMC UGMEB NEET(UG)-2026** PDF as a **provisional reference**. Never falsely label it as official NEET 2027 until an official 2027 notice is published, downloaded, hashed, and compared.

## Provisional Reference Details (Recovered & Hash-Verified)

| Field | Value |
| --- | --- |
| Version code in repo | `nmc-2026-map2` ([examples/syllabus/nmc-2026.json](../examples/syllabus/nmc-2026.json)) |
| Title | Updated syllabus for NEET(UG)-2026 |
| Publisher | National Medical Commission (UGMEB) |
| Official URL | https://nmc.org.in/whats-new/download/920 |
| Published date | `2025-12-22` |
| PDF SHA-256 | `39dbf78828116ebfe5cf7d1063b28db6b72148156d5364ba7a7381afeed4d750` |
| Local staged copy | `.audit/content-staging/raw/neet-nmc-2026.pdf` (matches `.audit/neet-nmc-2026.pdf` & `.audit/nmc-recheck.pdf`) |
| Structure | **50 official units** (`20` Physics, `20` Chemistry, `10` Biology) |

## Recovered Curriculum Mapping Summary (`nmc-2026-map2`, 482 rows)

- **Subjects:** `3` (`Physics`, `Chemistry`, `Biology`)
- **Units:** `50` | **Internal Chapters:** `50` | **Internal Topic groups:** `99`
- **Learning Objectives (`Concept`):** **`265`** (`109` Physics, `99` Chemistry, `57` Biology)
  - Chemistry strands: `43` Physical, `34` Organic, `17` Inorganic, `5` unclassified
  - Biology strands: `6` Botany, `6` Zoology, `45` unclassified *(needs specialist strand tagging)*
  - Class split: `118` Class 11, `118` Class 12, `29` Class 11/12
- **Reused stable IDs:** `ohm` (`p12-2`), `mole` (`c1-2`), `cell` (`b3-2`)
- **Candidate prerequisite edges:** `14` (`8` Required, `5` Recommended, `1` Cross-subject) — **0 reviewed**
- **Machine-readable matrix:** [docs/ACADEMIC_COVERAGE.csv](ACADEMIC_COVERAGE.csv) (`265` rows + header)

## Remaining Gaps / Ambiguities

- P1 missing/implicit objectives already flagged in [ACADEMIC_VALIDATION.md](ACADEMIC_VALIDATION.md): relative velocity, rolling friction, vertical circles, acid/base models, chromatography, fungal groups, pigments, lymph.
- `45` Biology and `5` Chemistry concepts need specialist strand labels.
- Official 2027 delta check pending release on `nmc.org.in` / `neet.nta.nic.in`.
