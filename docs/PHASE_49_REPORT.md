# Orbit NEET 2027 — Phase 49 Complete Student Journey Report

**Date:** 29 December 2026  
**External AI / Costs / Remote DB:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, paid API spend `INR 0`, Supabase untouched, zero Git commits/pushes.

## Complete Integrated 9-Step Student Product
1. **`/onboarding/profile/`** — Personal & academic profile (preferred/full name, optional age band, language, target year, class status, self-study/coaching/hybrid, resources, difficulties, coaching schedule; zero phone/ID/medical fields).
2. **`/onboarding/attempts/`** — Dynamic previous NEET attempts (`0` first-timer to `15` repeater rows), unknown subject scores allowed, computes trend & data completeness without inventing missing marks.
3. **`/onboarding/confidence/`** — Complete **`50`-chapter** canonical syllabus confidence matrix (`0–100%` slider + `Not studied yet` / `Studied but forgotten` / `Currently studying` / `Completed, needs revision` / `Unsure`). Explicit `0%` ≠ unanswered ≠ `Not studied`; never defaults unanswered chapters to `50%`.
4. **`/onboarding/diagnostic/`** — Full-syllabus adaptive diagnostic blueprint (`preview-full-syllabus-v2`: Stage A **`50`**, Stage B **`25`**, Stage C **`15`** = **`90`** target questions in resumable blocks, honest coverage preflight).
5. **`/baseline/`** — Analytical baseline report from real student evidence + live historical context + saves versioned `BaselineReportSnapshot`.
6. **`/onboarding/target/`** — Target NEET score (`100–720`), year, editable provisional exam date, days/weeks left, comparable gap ONLY if prior NEET marks exist (never multiplies diagnostic accuracy × 720!).
7. **`/onboarding/capacity/`** — Sustainable weekday/weekend self-study hours (coaching excluded to prevent double-counting!), rest days, session/break lengths, and interactive **`3 / 4 / 5 / 6 / 7 / 8 hr/day + custom`** scenario comparison table.
8. **`/onboarding/roadmap/`** — Personalized Master Roadmap combining deadline, baseline, gaps, prerequisites, retention, capped historical relevance (`<= 0.08` for unverified aggregates), capacity, and feasibility warning; **Confirm activates a real atomic `StudyPlan` via `study.planner`.**
9. **`/`** — Unified Personalized Dashboard answering *"What should I study right now?"* with target score, days left, workspace badge, and prominent **`Start today's study →`** CTA routing straight to the real next task.

## Focused Wizard UX
While `wizard_mode=True` on Steps 1–8, `base.html` hides the full main sidebar and mobile bottom nav so students stay focused. After activating the roadmap, the full Orbit navigation reveals cleanly.
