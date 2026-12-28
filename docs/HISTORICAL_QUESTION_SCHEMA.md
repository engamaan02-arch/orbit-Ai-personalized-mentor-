# Historical Question JSON Schema (Phase 5E)

Builds on [ACADEMIC_JSON_SCHEMA.md](ACADEMIC_JSON_SCHEMA.md) (`v1.0`). Historical questions remain **strictly separated** from original practice questions (`data_origin="authorized_pyq"` vs `"original"`).

Required/supported fields in `historical_exam`, `answer_key`, and `historical_pipeline`:
- Identity & occurrence: `historical_question_id`, `exam_id`, `year`, `session`, `official_date`, `paper_code`, `language`, `question_number`, `occurrence_count`, `linked_languages`, `linked_paper_codes`, `linked_years`, `dedup_fingerprint`.
- Content & keys: `stem`, `options`, `official_answer`, `revised_answer`, `status` (`provisional`/`official`/`revised`/`multiple_accepted`/`dropped`), `accepted_answers`, `revision_number`, `effective_date`, `history_count`, `was_revised`.
- Academic mapping: `subject`, `grade`, `syllabus_version`, `unit_code`, `chapter`, `topic`, `concept_id`, `secondary_concepts`, `prerequisites`, `question_type` (from 15-type taxonomy), `difficulty_estimate`, `empirically_calibrated=False`, `formula_refs`, `misconception_refs`.
- Governance: `source_url`, `extraction_confidence`, `rights_status`, `data_origin`, `review_state`.

Unknown fields stay explicit (`null` / `"unknown"`). Zero fabricated values permitted.
