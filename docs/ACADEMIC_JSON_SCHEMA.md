# Canonical Academic JSON Schema (`v1.0`)

Implemented in [academic_schema.py](file:///Users/amaan/Developer/NEET-AI/intelligence/academic_schema.py). Every pack wraps validated records in an immutable envelope:

```json
{
  "schema_version": "1.0",
  "record_type": "<one of 11 types>",
  "pack_id": "stable-pack-id",
  "count": 36,
  "checksum_sha256": "<sha256 of canonical sorted JSON records>",
  "meta": {},
  "records": []
}
```

## Supported Record Types (A–K)

| # | `record_type` | Required Fields | Operational Target |
| --- | --- | --- | --- |
| A | `syllabus` | `id, exam, year, title, organization, url, state` | `study.SyllabusVersion` |
| B | `concept` | `concept_id, subject, syllabus_version, unit_code, name, learning_objective, review_state` | `study.Concept` + `SyllabusNode` |
| C | `lesson` | `code, concept_id, subject, title, language, body_markdown, source_code, review_state` | `intelligence.Document` + `Chunk` |
| D | `formula` | `id, concept_id, subject, name, expression, variables` | Formula pack / RAG |
| E | `misconception` | `id, concept_id, subject, statement, correction` | Mistake / Mentor context |
| F | `question` | `code, family, concept, purpose, stem, a, b, c, d, answer, explanation, reference` | `study.imports` → `study.Question` (`Pending`) |
| G | `historical_exam` | `exam_id, exam, year, session, paper_code, language, rights_status, data_origin` | Future authorized PYQ store |
| H | `answer_key` | `key_id, exam_id, question_number, status, accepted_answers, data_origin` | Future authorized PYQ key store |
| I | `concept_relation` | `source_concept, target_concept, kind, syllabus_version, review_state` | `study.Dependency` |
| J | `academic_source` | `code, category, name, provider, reference, can_import, can_store, can_redistribute, verified` | `study.AcademicSource` |
| K | `historical_pattern_stats` | `stats_id, data_origin, years_covered, syllabus_version, metrics` | `intelligence.exam_analytics` output |

`verify_pack()` rejects unsupported schema versions, count mismatches, tampered checksums, duplicate options, invalid answers, self-edges, invalid SHA-256 digests, and unknown fields.
