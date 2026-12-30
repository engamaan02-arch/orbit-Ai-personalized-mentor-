# Phase 53 — Question Intelligence Audit (`11,438` Substantive Pending Qs)

Source: Read-only offline audit saved at `.audit/phase53/question_intelligence_audit.json` (`chmod 0600`, Git-ignored).  
Difficulty Basis: **`estimated_heuristic_not_empirically_calibrated`**  
Specialist Approved: **`0`**

## 1. Overall Eligibility & Integrity

| Metric | Count | Share / Note |
|---|---|---|
| Total substantive `Pending` questions | **`11,438`** | Total DB `study_question` rows = `11,518` (incl. `24` Demo + `56` stubs) |
| Eligible for private `Preview` pilot | **`11,436`** | `99.98%` pass structural checks (`0` bad options, `0` dup options, `0` bad keys) |
| Structurally quarantined | **`2`** | `short_stem_lt20`: `1`, `placeholder`: `1` |
| Unique independent families | **`2,363`** | `115` multi-variant families |
| Consecutive fresh full 180-Q mocks | **`10`** | `shortfalls={}` (Phy `486`, Chem `485`, Bio `911` eligible supply) |

## 2. Detected Question Formats (Recovered From Stem Text)

| Detected Format | Total | Physics | Chemistry | Biology |
|---|---:|---:|---:|---:|
| `conceptual_or_factual` | `7,617` | `1,789` | `1,663` | `4,165` |
| `match_the_following` | `2,191` | `242` | `346` | `1,603` |
| `numerical_calculation` | `909` | `678` | `216` | `15` |
| `reaction_organic` | `602` | `6` | `514` | `82` |
| `assertion_reason` | `66` | `21` | `16` | `29` |
| `statement_based` | `53` | `15` | `12` | `26` |

> All `11,438` rows remain stored with DB `kind='Single MCQ'`. Format recovery happens safely at render time without mutating frozen `Question` rows.

## 3. Estimated Difficulty (5-Band Heuristic — Not Empirically Calibrated)

| Band | Count |
|---|---:|
| `foundational` | `1,633` |
| `easy` | `2,531` |
| `medium` | `7,044` |
| `hard` | `189` |
| `advanced_application` | `41` |

## 4. Cognitive Demand & Explanation Quality

| Cognitive Demand | Count | Explanation Quality | Count |
|---|---:|---|---:|
| `recall` | `6,530` | `strong_detailed` | `6,157` |
| `application` | `3,740` | `adequate` | `5,053` |
| `comprehension` | `1,127` | `thin_lt40` | `228` |
| `multi_step_analysis` | `41` | — | — |
