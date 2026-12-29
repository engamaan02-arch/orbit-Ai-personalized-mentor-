# Baseline Estimation Policy

- **Never claims mastery from 1 question or same-family variants.**
- **Conservative provisional proficiency bands (`study/journey_service.py:estimate_chapter_proficiency`):**
  - `Not assessed`: `0` independent responses.
  - `Insufficient evidence`: `< 2` distinct independent families.
  - `Foundation required`: `< 45%` across `>= 2` families.
  - `Developing`: `45–74%` across `>= 2` families.
  - `Retention not yet verified`: `>= 75%` across `>= 2` families, delayed check pending.
  - `Demonstrated proficiency`: `>= 75%` across `>= 2` families + `>= 1` passed delayed check.
- **Calibration labels:** Compares numeric self-confidence against observed accuracy **only** when `families >= 2` (never diagnoses psychological traits).
- **Persistence:** Immutable versioned `BaselineReportSnapshot` records summary, all 50 chapters, calibration counts, and live historical context.
