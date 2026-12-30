# Adaptive Roadmap & Backlog Recovery Policy

Date: 30 December 2026  
Policy Version: `phase53-orchestrator-v1` (reusing `study/planner.py` + `study/journey_v2.py`)

## 1. Horizon & Capacity Honesty
- The roadmap derives usable capacity strictly from the student's configured daily/weekend hours, rest days, and fixed coaching commitments.
- Target feasibility (`evaluate_target_feasibility`) compares target score against the student's latest completed full-length 180-Q mock and remaining usable hours.
- **No false promises:** Orbit never guarantees a target score, rank, or admission in exchange for fixed study hours.

## 2. Sustainable 7-Day Backlog Recovery
When a student misses `>= 3` consecutive active study days (`evaluate_backlog_recovery`):
- Orbit flags `needs_recovery = True` and sets `recovery_days = 7`.
- Missed minutes are spread smoothly across the next 7 active study days rather than stacking unrealistic punitive catch-up days.
- Urgent mistake corrections and overdue retention checks stay protected ahead of low-priority new topics.
- Displayed gently as an actionable recovery banner on `/` (`Today`) and `/analytics/`.

## 3. Assessment Cadence & Subject Balance
- **Cumulative checks:** Recommended approximately every `2–3` active study days (`evaluate_assessment_cadence`).
- **Full-length 180-Q mocks:** Frequency adapts to exam horizon and baseline completion status, using fresh independent families (`10` consecutive full mocks available in `Preview` before family reuse).
- **Planner continuity & anti-starvation:** Focus blocks group short tasks (`<= 10 min`) into coherent `25–50 min` subject blocks inside evidence-based subject budgets so no subject is starved indefinitely.

## 4. Historical Intelligence Boundary
- Decoupled aggregate historical weighting (`cap <= 0.15`) influences prioritization once (no double-counting) and stays explicitly labelled as provisional sample frequency — **never** a prediction of exact NEET 2027 questions.
- Zero playable restricted historical PYQs (`rights_verified=False`).
