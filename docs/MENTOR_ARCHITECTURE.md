# Orbit AI Mentor Architecture (Phase 5B)

## Overview

The AI Mentor lives inside the existing `intelligence` Django app as a **read-only orchestration layer** over Orbit's deterministic learning engines and authorized RAG pipeline. It never duplicates grading, mastery, revision, diagnostics, planning, or coaching logic.

```text
Authenticated /mentor/ (intelligence/mentor_views.py)
  → Assessment & workspace guard (Demo | Reviewed; Independent blocked)
  → Teaching mode spec (intelligence/mentor_modes.py, 9 modes)
  → Minimized student context (intelligence/mentor_context.py, read-only)
  → Bounded conversation memory (intelligence/mentor_memory.py, unverified)
  → Authorized retrieval (intelligence/retrieval.py + documents.py)
  → Privacy & quota gateway (intelligence/gateway.py, DataClass.PRIVATE)
  → Offline grounded composition (no external calls in web runtime)
  → Strict response / citation / leak validator (intelligence/mentor_validate.py)
  → Atomic persistence (MentorSession, MentorTurn, MentorSummary)
  → Proposal-only follow-up links (existing study routes)
```

## Components

| File | Responsibility |
| --- | --- |
| `intelligence/models.py` + `migrations/0002_mentor.py` | 6 additive models: `MentorPreference`, `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorFeedback` |
| `intelligence/mentor_modes.py` | 9 teaching modes (`learn_basics`, `doubt`, `hint`, `numerical`, `mistake`, `quick_revision`, `socratic`, `diagram`, `why_wrong`), language copy (`English`/`Hindi`/`Hinglish`), deterministic `select_strategy()` |
| `intelligence/mentor_memory.py` | Preferences, session lifecycle, bounded turn window, idempotent `append_exchange`, rolling summary (respecting user edits), memory notes CRUD, deletion, retention purge, feedback |
| `intelligence/mentor_context.py` | Minimized concept-scoped reads from `study.mastery`, `study.revision`, `study.diagnostic_report`, `study.graph`, `Mistake`, `StudyPlan`, `CoachingActivity`; produces `local`, `external_safe`, SHA-256 `fingerprint`, and `DataClass.PRIVATE` |
| `intelligence/mentor_validate.py` | Assessment lock, reserved-question shape/fingerprint leak screening, HTML/script/injection checks, live `scope_docs` citation validation, false-mastery-claim blocking, static proposal allowlist, premise-check helper |
| `intelligence/mentor.py` | Orchestrator entrypoint `ask()` with early `request_id` idempotency check, offline grounded composition, hint ladder (1/3–3/3), pre/post assessment checks, and fail-closed `DataClass` enforcement |
| `intelligence/mentor_views.py` + `templates/mentor.html` + `static/mentor.{css,js}` | Authenticated `/mentor/` workspace preserving Orbit branding, dark/light tokens, KaTeX (`trust: false`), mobile (`390×844`) & desktop (`1440×900`) layouts, safe internal `next` redirects |
| `intelligence/admin.py` | Read-only `MentorFeedbackAdmin` review queue |

## Write boundaries

- **Allowed writes by Mentor:** `MentorPreference`, `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorFeedback`, plus `Usage`/`Gate` via `intelligence.gateway.dispatch`.
- **Forbidden writes:** `study.Attempt`, `study.Mistake`, `study.GradeChange`, `study.LearningEvent`, `study.DiagnosticSession`, `study.StudyPlan`, `study.Question`, `study.AcademicSource`, `study.SyllabusNode`, `study.Dependency`.
- Follow-up actions render strictly as static internal links (`/map/`, `/learning/`, `/planner/`, `/review/`, `/practice/`, `/diagnostics/`).

## Current activation boundary

- Default persistent state: `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`.
- Web runtime routes **offline only**. `GROQ` and `GEMINI` profiles remain restricted to `DataClass.SYNTHETIC` developer fixtures; `DataClass.PRIVATE` fails closed (`denied`).
- `diagram` mode is **text/caption-grounded only** (no arbitrary image uploads).
