# Historical Decision Acceptance Evaluation (Phase 48.5 Addendum)

**Disclaimer:** These are deterministic engineering acceptance tests on disposable fixtures and live read-only profiles. They verify software behavior and decision invariants — they do **not** prove educational effectiveness or empirical psychometric validity.

## 1. Mandatory Student A vs Student B Acceptance (Concept: `p1-1`, Disposable Test DB)

| Dimension | Student A (Weak Foundation) | Student B (Strong Foundation) |
|---|---|---|
| Input evidence | `confidence=20%`, `2` independent misses (`hl-d1`, `hl-p1`), `1` open mistake | `confidence=88%`, `2` independent hits (`hl-d1`, `hl-p1`), `0` open mistakes |
| Historical evidence used | `p1-1` profile (`N=1,285`, `8` sessions, `rights_verified=False`) | `p1-1` profile (`N=1,285`, `8` sessions, `rights_verified=False`) |
| Decision `stage` | **`foundation_recovery`** | **`mastery_extension`** |
| Recommended sequence | `foundation_review → guided_practice → prerequisite_check → standard_independent → fresh_retest` | `challenging_original → structured_neet_formats → delayed_retention_check → mock_reserve_eligible` |
| First selected candidate | `Guided` / `Easy` (never `Hard` or PYQ) | `Hard` original structured item |
| `allow_challenging_pyq` | `False` (weak foundation + `0` official NTA keys) | `False` (`0` official NTA keys & `rights_verified=False`) |
| Mock reserve (`hl-m1`) leaked? | **No** (excluded) | **No** (excluded) |
| Seen families (`fam-hl-d1`, `fam-hl-p1`) reused? | **No** (excluded) | **No** (excluded) |

## 2. Live DB Read-Only Profile Trace (`b5-2`, Top Observed Concept: `17` appearances / `7` sessions)
- **Student A (`confidence=20%`, `0` attempts):** `stage = "foundation_recovery"` → starts with concept review, guided practice, prerequisite check.
- **Student B (`confidence=88%`, `0` independent attempts):** `stage = "standard_building"` → Orbit refuses to equate subjective `88%` self-confidence with proven mastery, scheduling diagnostic verification first!

## 3. Additional Verified Scenarios (`21 / 21 OK`)
- **Mistake recovery (`build_mistake_response`):** Returns candidate misconceptions with explicit `"do NOT assert"` causality caveat, candidate prerequisites, guided recovery, and fresh unseen retest excluding seen wrong families.
- **Bounded planner priority (`rank_planner_priority`):** Historical sample bonus capped strictly `<= 0.15`; weak student (`weakness=1.0`) ranks decisively above strong student (`weakness=0.0`).
- **Mock provenance (`build_mock_blueprint`):** `authorized_historical` blocked cleanly (`blocked_rights_and_official_keys`); `historical_pattern_informed_original` tagged `is_authentic_pyq=False`.
- **Auth scoping & Brain tools:** Unauthorized calls strip `historical_question_refs`; `get_historical_learning_profile` and `recommend_historical_study_action` cite `sample_size`, `rights_verified=False`, and `NOT a probability`.
- **Cognitive demand comparison & live content feedback:** `hl-h1` (`Match List`) scores above `hl-g1` (`Guided`); live `db.sqlite3` feedback reports:
  - Substantive Pending: **`11,396`** across **`2,321`** families (**`106`** families with `>= 10` variants!)
  - `match_the_following`: **`6` (`0.05%`)** original vs **`12.1%`** historical
  - `statement_based`: **`37` (`0.32%`)** original vs **`9.0%`** historical
  - `assertion_reason`: **`51` (`0.45%`)** original vs **`3.0%`** historical
  - `numerical_calculation`: **`1,142` (`10.02%`)** original vs **`21.7%`** historical
  - `hard_label_count`: **`178`** (`189` Hard-tier items downgraded by structural heuristic)

## 4. Test Execution Summary
- `ruff check`: clean (1 import-order fix applied via `--fix`).
- `manage.py test intelligence.test_historical_learning study.test_phase485 intelligence.test_phase5e intelligence.test_phase5f`: **`21 / 21 OK` in `3.237 s`**.
