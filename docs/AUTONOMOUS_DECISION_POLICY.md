# Orbit Autonomous Decision Policy (`phase53-orchestrator-v1`)

Implemented in [study/orchestrator.py](file:///Users/amaan/Developer/NEET-AI/study/orchestrator.py).

## 1. Difficulty-Aware 8-State Mastery Rules
Evaluated **only** on submitted, non-invalid, independent, non-guess attempts (`confidence` not in `{"Guess", "I don't know"}`):

1. **`Unassessed`** — `0` independent non-guess attempts (never treated as `0%` weakness).
2. **`Foundational learning required`** — open mistake OR accuracy `< 45%`.
3. **`Developing`** — independent attempts exist but fewer than `2` distinct families or `< 60%` accuracy.
4. **`Basic understanding demonstrated`** — `>= 2` distinct families and accuracy `>= 60%` (even if all Easy).
5. **`Application demonstrated`** — `>= 2` distinct `Medium+` correct families and accuracy `>= 65%`.
6. **`Strong evidence`** — `>= 3` distinct `Medium+` correct families, `>= 1` distinct `Hard` correct family, accuracy `>= 80%`, delayed retention pending.
7. **`Retained`** — meets `Strong evidence` **AND** passed delayed retention check.
8. **`Weakness reopened`** — previously strong concept failed a delayed retention check OR reopened via a new miss.

**Anti-inflation rule:** Solving `100` Easy questions never produces `Strong evidence` or `Retained`.

## 2. Priority & Next-Action Decision Rules
`decide_next_activity(user, workspace)` returns one versioned, deterministic packet containing:
- `policy_version`: `"phase53-orchestrator-v1"`
- `primary_action`: single next step with `title`, `url`, `reason`, `duration_minutes`, `duration_label`
- `backlog_recovery`: consecutive missed days & 7-day sustainable recovery recommendation
- `assessment_cadence`: cumulative check every `2–3` study days + horizon-aware full-mock cadence
- `target_feasibility`: honest target score vs latest full mock & remaining usable capacity (**never promises a score for fixed hours**)
- `external_lecture`: triggered when a concept accumulates repeated misses (recommends targeted external/PW-style lecture **with explicit rule: watching alone never increases mastery**)
- `external_ai_used`: `False`, `external_ai_cost_inr`: `0`

## 3. Safe Student Question Reporting Policy
Implemented in [study/reporting.py](file:///Users/amaan/Developer/NEET-AI/study/reporting.py):
- Supported reasons (`9`): `incorrect_key`, `ambiguous`, `multiple_correct`, `incorrect_explanation`, `missing_info`, `broken_diagram`, `incorrect_formula`, `formatting`, `out_of_syllabus`.
- Persists append-only on `LearningEvent` linked to the student's owned `Attempt` (`policy="phase53-report-v1"`, `auto_regraded=False`).
- **Never** edits `Question.key`, `Question.notes`, or student grades automatically.
