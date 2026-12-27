# Unified AI Academic Tool Contract (Phase 5D.3)

Implemented in [academic_tools.py](file:///Users/amaan/Developer/NEET-AI/intelligence/academic_tools.py) (`TOOL_REGISTRY`, 12 read-only controlled tools). Reuses existing `study` & `intelligence` services with zero duplicated engine logic.

| Tool | Delegated Service | Privacy | Assessment Guard | Notes |
| --- | --- | --- | :---: | --- |
| `search_academic_content` | `intelligence.retrieval.retrieve` | Public/Authorized | Via workspace | Excludes unapproved docs from `Reviewed` |
| `get_concept` | `study.Concept` + `SyllabusNode` | Public | No | Reports `origin_version` + `syllabus_version` |
| `search_formulas` | `intelligence.retrieval.search_formulas` | Public/Authorized | Via workspace | Prioritizes formula-bearing chunks |
| `search_pyqs` | `study.Question` (`Official paper`, verified, approved) | Public | No | Returns `unavailable_rights_pending` (0 today); never exposes keys |
| `analyse_exam_patterns` | `intelligence.exam_analytics.analyse_exam_patterns` | Public/Synthetic | No | Enforces `synthetic_warning` guard |
| `get_prerequisites` | `study.Dependency` + `study.graph.Graph` | Public | No | Separates `reviewed` vs `candidates` |
| `get_student_mastery` | `study.mastery.states` | **PRIVATE** | Owner-scoped | Never sent to external providers |
| `get_student_mistakes` | `user.mistake_set` | **PRIVATE** | Owner-scoped | No answer keys exposed |
| `select_questions` | `study.mastery.eligible` | **PRIVATE** | **Blocked during active attempt/diagnostic** | Counts/families only, zero keys |
| `get_revision_schedule` | `study.revision` | **PRIVATE** | Owner-scoped | Read-only due queue |
| `analyse_mock_test` | `user.attempt_set` | **PRIVATE** | **Blocked during active attempt/diagnostic** | Submitted attempts summary only |
| `propose_study_plan` | `study.StudyPlan` | **PRIVATE** | Owner-scoped | Proposal-only, never mutates plans |
