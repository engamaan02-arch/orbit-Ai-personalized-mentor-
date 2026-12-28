# Historical Intelligence AI Integration (Phase 5E)

Reuses the 12-tool read-only contract in [academic_tools.py](file:///Users/amaan/Developer/NEET-AI/intelligence/academic_tools.py) plus [historical_pipeline.py](file:///Users/amaan/Developer/NEET-AI/intelligence/historical_pipeline.py) and `/historical/` ([historical_views.py](file:///Users/amaan/Developer/NEET-AI/intelligence/historical_views.py)).

- `search_pyqs()` returns `status="unavailable_rights_pending"` (`0` items today) — never mixes original practice MCQs into PYQs and never exposes answer keys.
- `analyse_exam_patterns()` enforces `synthetic_warning` and returns `no_data` when empty.
- `analyse_exam_metadata()` serves verified `2005–2026` structural changes without fabricating topic frequencies.
- Active-assessment guards remain enforced on `select_questions()` and `analyse_mock_test()`.
- Retrieval remains bounded per query (never dumps the full corpus into model prompts).
