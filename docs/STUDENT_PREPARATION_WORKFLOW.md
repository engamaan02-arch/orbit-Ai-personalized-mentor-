# Student Preparation Workflow (Orbit NEET 2027)

Core loop: **Open Orbit → Follow the recommended activity → Complete it → Receive feedback → Continue to the next activity.**

## 1. First-Time Student Journey
1. **Sign in** with administrator-provisioned private account (`Demo` or authorized `Preview` workspace; public signup disabled).
2. **Complete Onboarding** (Steps 1–8): profile, previous NEET attempts, chapter-wise confidence ratings (`50/50` chapters, high confidence is never skipped), diagnostic step.
3. **Full-Syllabus Baseline Diagnostic:**
   - Adaptive multi-stage Preview diagnostic on `/onboarding/diagnostic/`, **or**
   - **`Mandatory 180-Q Baseline Diagnostic`** (`45P / 45C / 90B`, `180 min`, `+4/-1/0`, max `720`) via `/onboarding/diagnostic/` or `/mocks/` (`mode_kind="baseline_180"`). Never silently shortened below `180` questions.
4. **Baseline Report → Target & Capacity → Activate Roadmap.**

## 2. Daily Study Loop
- **`/` (`Today`):** Single primary recommended action (plus gentle 7-day backlog recovery notice if missed `>= 3` days), today's time budget, built-in Orbit mocks, and external mock score log.
- **`/planner/`:** Preview plan changes via the 5-card delta summary, inspect expandable subject-focused study blocks, confirm to apply, and track completion.
- **`/practice/` & `/learning/`:** Fresh independent practice, mistake correction, independent retest, and delayed retention checks.
- **`/brain/`:** Offline deterministic AI Teacher (English, Hindi, Hinglish) with searchable concept picker, worked derivations, and KaTeX math rendering (`₹0`).
- **`/mocks/`:** Full 180-Q mocks, Subject/Chapter/Weak-Concept/Custom tests with server-side timer, autosave, and universal structured question rendering (Match tables, Assertion-Reason, Statement I/II).
- **`/mocks/<id>/result/`:** Detailed score breakdown, mistake links, and collapsed **"Report issue with this question"** form (`POST /report-question/` — never auto-changes canonical answer keys).
- **`/analytics/`:** Deep breakdown separating full timed mocks, Physics, Physical/Organic/Inorganic Chemistry, and Botany/Zoology independent checks.

## 3. External Lecture / Coaching Loop
- When a concept accumulates repeated mistakes, `recommend_external_lecture()` recommends a targeted external lecture (e.g., PW-style concept rebuild).
- **Evidence rule:** Watching a lecture alone **never** increases mastery. Mastery advances only via fresh, independent, non-guess checks.
