# Orbit NEET 2027 — Personalized Roadmap Integration

**Date:** 29 December 2026  
**Implementation:** `study/journey_views.py::onboarding_roadmap()` → `study.planner.build()` → atomic `StudyPlan`

## Single Authoritative Scheduler
Onboarding Step 6 **reuses** Orbit's existing `study.planner` engine directly rather than creating a second competing scheduler. Confirmation executes inside `transaction.atomic()` with `lock_student(user)`, creating a versioned `StudyPlan` snapshot (`generation = last + 1`) and preserving completed `PlannedWork`.

## Inputs Consumed
- Daily & weekend availability (`Profile.minutes`, `PlanningPreferences`)
- Block/break durations (`session_minutes`, `break_minutes`, `20%` buffer)
- Coaching fixed classes & homework backlog (`CoachingActivity`)
- Independent evidence, due retention checks, open mistakes (`Mistake`, `Attempt`)
- Subjective confidence & baseline gaps (`ChapterConfidence`)

## Historical Weightage Guard
Zero invented historical chapter weightages are applied while authorized historical PYQ papers remain `0`. Replanning after reduced availability or new mistakes continues through `/planner/` with preview-before-confirm safety.
