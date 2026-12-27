# Question Intelligence Architecture (Phase 5C)

## Design principle: One Canonical Question Bank

Phase 5C lives inside the existing `intelligence/` app and **never creates a second approved question bank**. `study.models.Question` remains the sole canonical pool eligible for student assessments.

```text
Staff /qi/ (intelligence/qi_views.py)
  → GenerationRequest (bounded batch 1–5, strategy, source scope, policy qgen-v1)
  → RAG grounding (intelligence.retrieval.retrieve — blocks if evidence missing)
  → Provider & quota gateway (intelligence.gateway.dispatch, offline default)
  → Subject & distractor screening (intelligence/qi_screening.py)
  → Family / duplicate / paraphrase check (intelligence/qi_family.py, local vectors)
  → QuestionCandidate (review_status="Pending", difficulty_calibrated=False)
  → Independent staff review (reviewer ≠ author for Reviewed)
  → Idempotent handoff via study.imports.commit() → Question(state="Pending")
  → Existing study.content.decide() staff approval workflow
```

## Components

| File | Responsibility |
| --- | --- |
| `intelligence/models.py` + `migrations/0003_question_intelligence.py` | `GenerationRequest`, `QuestionCandidate`, `CandidateReviewEvent` (additive; pending persistent DB upgrade) |
| `intelligence/qi_strategies.py` | 9 generation strategies, synthetic offline fixture generator, transparent uncalibrated difficulty estimator (`qcandidate-v1`) |
| `intelligence/qi_screening.py` | Physics, Chemistry (incl. atom & charge balance), Biology evidence overlap, distractor, length-bias, leak & injection screening |
| `intelligence/qi_family.py` | Exact/reordered duplicate (`fingerprint`), numeric variant (`shape`), local feature-hash paraphrase (`>= 0.85`), learner exposure check |
| `intelligence/qi_service.py` | `generate_candidates`, `revise_candidate`, `review_candidate`, `handoff_to_import`, non-personal `recommendation_specs` |
| `intelligence/qi_views.py` + `templates/qi/*.html` + `static/qi.css` | Staff-only `/qi/` dashboard, detail, screening findings, review & pending-import handoff |
| `intelligence/admin.py` | Read-only `GenerationRequestAdmin` & `QuestionCandidateAdmin` |

## Hard invariants

- No candidate can directly become `Question(state="Approved")`.
- Missing approved evidence in `Reviewed` sets `state="Insufficient"` (never fabricates).
- `DataClass.PRIVATE` fails closed against external providers (`GROQ`, `GEMINI`).
- Student performance data stays internal; `recommendation_specs()` emits concept-level inventory gaps only.
