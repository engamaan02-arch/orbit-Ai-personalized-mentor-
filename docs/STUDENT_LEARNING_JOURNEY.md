# Orbit NEET 2027 — Complete Student Learning Journey

**Date:** 29 December 2026  
**Architecture:** Integrated Django + SQLite/PostgreSQL pilot reusing existing engines (`study.diagnostics`, `study.engine`, `study.mastery`, `study.revision`, `study.planner`, `study.coaching`, `intelligence.brain`).

## End-to-End Flow

```
Public Entry (/welcome/)
  -> Private Invite-Only Email Registration (/register/)
  -> Email Verification (/verify-email/<token>/)
  -> Step 1: Academic Profile (/onboarding/profile/)
  -> Step 2: Study Availability (/onboarding/availability/)
  -> Step 3: Full-Syllabus Chapter Confidence Matrix (/onboarding/confidence/)
  -> Step 4: Multi-Stage Adaptive Diagnostic Blueprint (/onboarding/diagnostic/)
  -> Step 5: Academic Baseline Report (/baseline/)
  -> Step 6: Study Roadmap Preview & Atomic Confirmation (/onboarding/roadmap/)
  -> Step 7: Personalized Dashboard (/) + Unified Continue Learning (/continue/)
       -> Concept Learning (/map/)
       -> Guided & Independent Practice (/practice/, /quiz/<pk>/)
       -> Mistake Correction (/review/, /mistake/<pk>/)
       -> Independent Retest
       -> Delayed Retention Checks (/learning/)
       -> Continuous Study-Plan Adaptation (/planner/)
```

## Authentication & Private Access Controls
- **Default mode:** `ORBIT_REGISTRATION_MODE=invite_only` (`open` and `disabled` supported via env).
- **Email-first:** Normalized case-insensitive email uniqueness in `AccountSecurity`; no technical username required during signup; legacy username accounts (`student`, `demo`, `orbit_uploader`, `orbit_reviewer`) preserved cleanly.
- **Security:** Single-use SHA-256 hashed verification (`24h`) and reset (`1h`) tokens (`EmailToken`), `60s` resend cooldown, sliding-window rate limiting, generic safe forgot-password responses (no user enumeration), zero staff/reviewer role escalation.
- **Mail backend:** Local `locmem`/`console` backend at `INR 0`; production SMTP must be configured explicitly outside the repo.
- **No Supabase Auth duplication:** Uses native Django authentication architecture exclusively.

## Persistent Resume & Continue Learning
`StudentOnboarding` persists `current_step`, `completed_steps`, and `dismissed_for_legacy`. `study.journey_service.continue_learning(user, workspace)` prioritizes:
1. Unfinished single `Attempt` (`/quiz/<pk>/`)
2. Active/paused `DiagnosticSession` (`/diagnostics/<pk>/`)
3. Incomplete onboarding step (new users only)
4. Highest-priority item from authoritative `study.engine.queue()` (retention → retest → investigation → diagnostic)
5. Confirmed `StudyPlan` (`/planner/`)
6. Fallback exploration (`/map/`)
