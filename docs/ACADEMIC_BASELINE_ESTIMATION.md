# Orbit NEET 2027 — Academic Baseline Estimation

**Date:** 29 December 2026  
**Implementation:** `study/journey_service.py::estimate_chapter_proficiency()` & `build_baseline_report()`

## Proficiency Bands (No False Precision)
Rather than emitting fabricated decimal mastery percentages, each chapter reports one honest evidence-based band plus sample size, distinct family count, difficulty tiers attempted, and explicit uncertainty:

| Band | Criteria |
|---|---|
| `Not assessed` | `0` eligible independent responses |
| `Insufficient evidence` | `1` independent family attempted (regardless of repetitions) |
| `Foundation required` | `>= 2` families, independent accuracy `< 45%` |
| `Developing` | `>= 2` families, accuracy `45%–74%` |
| `Retention not yet verified` | `>= 2` families, accuracy `>= 75%`, `0` delayed checks passed |
| `Demonstrated proficiency` | `>= 2` families, accuracy `>= 75%`, `>= 1` delayed retention check passed |

## Key Measurement Guarantees
- **Family diversity:** Repeated variants from the same template family count as **1** independent family.
- **No retention inflation:** Immediate diagnostic success cannot produce `Demonstrated proficiency`.
- **Workspace isolation:** Guided answers, invalid/regraded exclusions, and Demo attempts never contaminate Reviewed baselines.
- **No fake predictions:** Historical exam score predictions and probability percentages remain hidden (`0` authorized historical PYQs).
