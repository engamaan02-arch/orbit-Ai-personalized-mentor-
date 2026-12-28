# Historical Analytics & Backtesting Evaluation (Phase 5E)

- **Real structural metadata coverage:** `33` verified sessions spanning **`2005–2026`** (`analyse_exam_metadata()`).
- **Real question-level analytics:** `status="no_data"` (`0` authorized papers/keys acquired).
- **Synthetic engineering validation (`test_phase5e.py`):** Verified `resolve_effective_answer_keys()`, `score_response_with_key()`, `deduplicate_historical_questions()`, `estimate_difficulty(empirically_calibrated=False)`, and `backtest_concept_priority()` (`synthetic_warning=True`, `recall=0.5`, strict train/test year split preventing future leakage).
- **Rule:** Never report synthetic backtest numbers as real NEET predictive accuracy.
