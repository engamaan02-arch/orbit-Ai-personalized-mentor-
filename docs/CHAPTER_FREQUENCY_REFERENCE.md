# Longitudinal NEET Chapter & Topic Frequency Reference (2010–2026)

**Status:** `owner_supplied_external_aggregate_unverified`  
**Counting methodology:** `unverified_external_publisher` (NOT independently verified unique PYQs; NOT added to Orbit's imported historical question inventory!)  
**Structured JSON:** `.audit/historical-papers/analysis/chapter_frequency_reference.json`  
**Mapping CSV:** [HISTORICAL_REFERENCE_MAPPING.csv](file:///Users/amaan/Developer/NEET-AI/docs/HISTORICAL_REFERENCE_MAPPING.csv)

## 1. Exact Reconciliation

| Subject | Visible Entries | Aggregate Reported Count |
|---|---:|---:|
| Biology | `32` | **`3917`** |
| Chemistry | `21` | **`2017`** |
| Physics | `27` | **`2277`** |
| **Total** | **`80`** | **`8211`** |

> **Missing Data Notice (`missing_not_zero`):** `Ray Optics and Optical Instruments` (`p16-ch`) was **not visible** in the supplied screenshots. Missing rows must **never** be interpreted as zero historical importance.

## 2. Top 15 External Aggregate Chapters (Descriptive Reference Only)

| Subject | Original Chapter | Canonical (`nmc-2026-map2`) | Reported | Years | Reported Most-Asked Topic |
|---|---|---|---:|---|---|
| Biology | Principles of Inheritance and Variation | `b7-ch` Inheritance and evolution | `201` | 2010–2026 | Mendelian Disorders |
| Biology | Molecular Basis of Inheritance | `b7-ch` Inheritance and evolution | `198` | 2010–2026 | Transcription |
| Biology | Cell: The Unit of Life | `b3-ch` Cells | `196` | 2010–2026 | Cell Membrane |
| Biology | Morphology of Flowering Plants | `b2-ch` Organism structure | `171` | 2010–2026 | The Flower |
| Biology | Human Health and Disease | `b8-ch` Biology and society | `165` | 2010–2026 | Immunity |
| Physics | Current Electricity | `p12-ch` DC circuits | `165` | 2010–2026 | Electrical Instruments |
| Biology | Animal Kingdom | `b1-ch` Living diversity | `164` | 2010–2026 | Phylum Chordata |
| Biology | Biomolecules | `b3-ch` Cells | `162` | 2010–2026 | Enzymes |
| Biology | Sexual Reproduction in Flowering Plants | `b6-ch` Reproductive systems | `157` | 2010–2026 | Pre-Fertilisation: Structure and Events |
| Chemistry | Chemical Bonding and Molecular Structure | `c3-ch` Chemical bonding | `153` | 2010–2026 | VSEPR Theory |
| Biology | Ecosystem | `b10-ch` Ecology | `149` | 2010–2026 | Ecosystem: Structure and Function |
| Biology | Biological Classification | `b1-ch` Living diversity | `144` | 2010–2026 | Kingdom Monera |
| Chemistry | Equilibrium | `c6-ch` Chemical equilibria | `144` | 2010–2026 | Equilibrium Constant |
| Biology | Biotechnology: Principles and Processes | `b9-ch` Biotechnology in society | `143` | 2010–2026 | Tools of Biotechnology |
| Biology | Human Reproduction | `b6-ch` Reproductive systems | `142` | 2010–2026 | Pregnancy |

## 3. Independent Cross-Validation (External 2010–2026 vs Extracted 2020–2026 Sample)

Compared **50** canonical chapters without summing datasets (`external_total=8211` vs `extracted_mapped_total=1623`).
**Flagged divergences (> 2.0 pp) or missing external rows:** `7`.

| Canonical Chapter | External Count (%) | Extracted Sample Count (%) | Diff (pp) | Flag |
|---|---:|---:|---:|---|
| `b1-ch` Living diversity | 472 (5.75%) | 27 (1.66%) | 4.09 | `divergence_gt_2pp` |
| `b10-ch` Ecology | 353 (4.3%) | 52 (3.2%) | 1.1 | `aligned_within_2pp` |
| `b2-ch` Organism structure | 416 (5.07%) | 21 (1.29%) | 3.78 | `divergence_gt_2pp` |
| `b3-ch` Cells | 463 (5.64%) | 76 (4.68%) | 0.96 | `aligned_within_2pp` |
| `b4-ch` Plant metabolism and growth | 262 (3.19%) | 43 (2.65%) | 0.54 | `aligned_within_2pp` |
| `b5-ch` Human systems | 514 (6.26%) | 76 (4.68%) | 1.58 | `aligned_within_2pp` |
| `b6-ch` Reproductive systems | 374 (4.55%) | 51 (3.14%) | 1.41 | `aligned_within_2pp` |
| `b7-ch` Inheritance and evolution | 535 (6.52%) | 468 (28.84%) | 22.32 | `divergence_gt_2pp` |
| `b8-ch` Biology and society | 277 (3.37%) | 21 (1.29%) | 2.08 | `divergence_gt_2pp` |
| `b9-ch` Biotechnology in society | 251 (3.06%) | 15 (0.92%) | 2.14 | `divergence_gt_2pp` |
| `c1-ch` Chemical quantities | 58 (0.71%) | 3 (0.18%) | 0.53 | `aligned_within_2pp` |
| `c10-ch` Main group chemistry | 138 (1.68%) | 2 (0.12%) | 1.56 | `aligned_within_2pp` |
| `c11-ch` Transition elements | 114 (1.39%) | 16 (0.99%) | 0.4 | `aligned_within_2pp` |
| `c12-ch` Coordination chemistry | 121 (1.47%) | 18 (1.11%) | 0.36 | `aligned_within_2pp` |
| `c13-ch` Organic analysis | Missing (`not zero`) | 8 (0.49%) | — | `missing_external_not_zero` |
| `c14-ch` Organic foundations | 127 (1.55%) | 12 (0.74%) | 0.81 | `aligned_within_2pp` |
| `c15-ch` Hydrocarbon chemistry | 104 (1.27%) | 14 (0.86%) | 0.41 | `aligned_within_2pp` |
| `c16-ch` Organohalogen chemistry | 79 (0.96%) | 6 (0.37%) | 0.59 | `aligned_within_2pp` |
| `c17-ch` Oxygen functional groups | 214 (2.61%) | 21 (1.29%) | 1.32 | `aligned_within_2pp` |
| `c18-ch` Nitrogen functional groups | 94 (1.14%) | 8 (0.49%) | 0.65 | `aligned_within_2pp` |
| `c19-ch` Biological molecules | 71 (0.86%) | 17 (1.05%) | 0.19 | `aligned_within_2pp` |
| `c2-ch` Atomic structure | 88 (1.07%) | 12 (0.74%) | 0.33 | `aligned_within_2pp` |
| `c20-ch` Practical chemistry | 7 (0.09%) | 14 (0.86%) | 0.77 | `aligned_within_2pp` |
| `c3-ch` Chemical bonding | 153 (1.86%) | 29 (1.79%) | 0.07 | `aligned_within_2pp` |
| `c4-ch` Chemical energetics | 96 (1.17%) | 10 (0.62%) | 0.55 | `aligned_within_2pp` |
| `c5-ch` Solutions | 85 (1.04%) | 23 (1.42%) | 0.38 | `aligned_within_2pp` |
| `c6-ch` Chemical equilibria | 144 (1.75%) | 47 (2.9%) | 1.15 | `aligned_within_2pp` |
| `c7-ch` Redox and electric cells | 156 (1.9%) | 17 (1.05%) | 0.85 | `aligned_within_2pp` |
| `c8-ch` Reaction rates | 97 (1.18%) | 31 (1.91%) | 0.73 | `aligned_within_2pp` |
| `c9-ch` Periodicity | 71 (0.86%) | 7 (0.43%) | 0.43 | `aligned_within_2pp` |
| `p1-ch` Measurement | 65 (0.79%) | 3 (0.18%) | 0.61 | `aligned_within_2pp` |
| `p10-ch` Periodic motion and waves | 155 (1.89%) | 23 (1.42%) | 0.47 | `aligned_within_2pp` |
| `p11-ch` Electric fields | 167 (2.03%) | 33 (2.03%) | 0.0 | `aligned_within_2pp` |
| `p12-ch` DC circuits | 165 (2.01%) | 16 (0.99%) | 1.02 | `aligned_within_2pp` |
| `p13-ch` Magnetism | 178 (2.17%) | 34 (2.09%) | 0.08 | `aligned_within_2pp` |
| `p14-ch` Induction and AC | 146 (1.78%) | 23 (1.42%) | 0.36 | `aligned_within_2pp` |
| `p15-ch` Electromagnetic radiation | 50 (0.61%) | 15 (0.92%) | 0.31 | `aligned_within_2pp` |
| `p16-ch` Ray and wave optics | 85 (1.04%) | 44 (2.71%) | 1.67 | `aligned_within_2pp` |
| `p17-ch` Photons and matter waves | 92 (1.12%) | 21 (1.29%) | 0.17 | `aligned_within_2pp` |
| `p18-ch` Atomic and nuclear models | 155 (1.89%) | 19 (1.17%) | 0.72 | `aligned_within_2pp` |
| `p19-ch` Semiconductor circuits | 122 (1.49%) | 32 (1.97%) | 0.48 | `aligned_within_2pp` |
| `p2-ch` Kinematics | 122 (1.49%) | 17 (1.05%) | 0.44 | `aligned_within_2pp` |
| `p20-ch` Experimental interpretation | Missing (`not zero`) | 31 (1.91%) | — | `missing_external_not_zero` |
| `p3-ch` Forces | 111 (1.35%) | 14 (0.86%) | 0.49 | `aligned_within_2pp` |
| `p4-ch` Work and energy | 116 (1.41%) | 22 (1.36%) | 0.05 | `aligned_within_2pp` |
| `p5-ch` Rotation | 125 (1.52%) | 29 (1.79%) | 0.27 | `aligned_within_2pp` |
| `p6-ch` Gravitational fields | 89 (1.08%) | 34 (2.09%) | 1.01 | `aligned_within_2pp` |
| `p7-ch` Matter and heat | 199 (2.42%) | 23 (1.42%) | 1.0 | `aligned_within_2pp` |
| `p8-ch` Thermal processes | 77 (0.94%) | 14 (0.86%) | 0.08 | `aligned_within_2pp` |
| `p9-ch` Kinetic theory | 58 (0.71%) | 11 (0.68%) | 0.03 | `aligned_within_2pp` |

## 4. Limitations & Syllabus Safeguards
- **Out-of-syllabus guard:** Entries referencing trimmed/removed historical topics (e.g., parts of *p-Block*, *Neural Control*, *Transistors*, *Radioactivity*) carry explicit NMC 2026 notes — Orbit must **not** teach removed content solely because historical counts mention it.
- **Unverified aggregate ≠ official weightage:** Never label these numbers as official NEET 2027 chapter weightages.
- **Topic diversity:** Reported most-asked topics do **not** mean other topics in the chapter can be skipped.
