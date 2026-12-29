# PYQ Usage, Exposure & Reserve Policy (Phase 48.5 Addendum)

**Status:** Active engineering policy (`HistoricalReservePolicy` in `intelligence/historical_learning.py`).

## 1. Current Rights & Key Authority State
- Owner-supplied PDFs processed privately: **`9` files / `8` distinct sessions** (`2020–2026` incl. `Re-NEET 2026`).
- **`rights_verified=False`** across all 9 PDFs — possession of a PDF does **not** grant redistribution or public delivery rights.
- **`official_nta_final_keys=0`** — only `178` coaching-provided keys parsed from NEET 2021 (Xylem Learning).
- Therefore **`allow_unverified_pyqs_as_scored = False`** and `authorized_historical` mock creation returns `blocked_rights_and_official_keys`.

## 2. Four Distinct Exposure Pools
1. **`teaching_example`:** Concept explanations cite factual session metadata, observed formats, and solving methods — never reproducing protected full text publicly.
2. **`practice`:** Eligible original Pending items (inside authorized `Preview`) or future authorized PYQs marked non-reserved.
3. **`assessment_reserve`:** Held-out independent retest and retention families; excluded from guided teaching.
4. **`mock_reserve`:** Items with `reserved=True` or `purpose in ("Mock", "Simulation")` — strictly excluded from everyday `select_unseen_candidates()`.

## 3. Seen-Family & Solution Contamination Prevention
`_student_exposure()` tracks for every `(user, concept_id)`:
- Seen `question_id`
- Seen `family` (prevents memorized variants from counting as independent evidence)
- Seen submitted solutions (blocks families whose answers were already revealed)

## 4. Authentic PYQ vs Pattern-Informed Original Distinction
- `historical_pattern_informed_original` mocks are explicitly tagged `is_authentic_pyq=False` and labeled *"NOT actual PYQs"*.
- Orbit refuses to backfill missing historical questions with invented text while claiming authenticity.
- `Reviewed` and `Independent` workspaces remain 100% approval-gated (`0` approved questions).
