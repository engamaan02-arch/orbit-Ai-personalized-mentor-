# Phase 52 — Student-First UX Audit (Before vs After)

Date: 30 December 2026  
Schema Migrations Added: **0**  
External AI / CDN Spend: **₹0**  
Student Data Modified: **0** (all captures on strictly isolated disposable SQLite DB via `config/test_guard.py`)

---

## Original UX Problems Reproduced & Fixed

| # | Severity | Page / Component | Original Problem Reproduced | Resolution Implemented |
|---|---|---|---|---|
| 1 | **P0** | `/mocks/` (`390px` mobile light) | Horizontal overflow reproduced: **`403px > 390px`** (`capture_ux.py before`). | Added `min-width: 0` on `.grid > *`, `.grid-2 > *`, `.card`, responsive `.mock-form-2col` stacking, and `.table-wrap table { min-width: 480px; }` inside horizontal scroll container → **`0` overflows across all 6 viewports (`1440–320px`)**. |
| 2 | **P1** | `/planner/` Preview | Changed task timings rendered as one dense comma-separated paragraph (`Changed times · ...`). | Replaced with structured **5-card delta summary** (Newly scheduled / Rescheduled / Moved to later day *(explicitly not deleted)* / Unchanged / `old → new` human duration), collapsible **subject-grouped detailed changes**, crisp **Apply Plan** vs **Keep Current**, and explicit no-change state. |
| 3 | **P1** | `/planner/` Today's Timeline | Horizontal wrapping chips + endlessly repeated flat task cards with developer strings (`allocation`, `criteria`). | Replaced with **vertical chronological study-session timeline** (`.p52-session`), grouping contiguous same-subject tasks while keeping breaks & coaching separate, highlighting `Up next` session with `Continue Study →`, completion progress bar, human durations (`3h 34m`), and every individual task control (`Start`, `Protect`, `Defer`, `Mark Done`) preserved inside. |
| 4 | **P1** | `/planner/` Rolling Roadmap & Capacity | Dense single-line technical metrics (`Fixed coaching / Flexible / Independent capacity`). | Replaced with **date-card grid** (`.p52-day-grid`) distinguishing `Rest day`, `Unscheduled`, and study totals + collapsible workload/blockers/version accordion. |
| 5 | **P1** | `/` Overview | Duplicate primary recommendation (`continue_rec` card AND second `Recommended next` card); built-in mocks absent. | Consolidated into **one primary hero recommendation card**, clean `Today's time budget` (`|human_duration`), and side-by-side **Orbit Timed Mocks** + **External Mock Scores** cards. |
| 6 | **P1** | `/review/` Revision & Mistakes | No filter chips, no search box, raw `#id` badges, long flat list of upcoming checks. | Added **Pending / Due Today / Resolved / All** filter chips, search bar, friendly status labels (`|friendly_label`), direct `Teach concept →` link, and collapsed upcoming queue accordion. |
| 7 | **P1** | `/progress/` Analytics | Flat attempt dump with zero subject summary bars. | Added **Subject Performance Summary** progress bars (independent checks only; unassessed never shown as `0%` mastery), separated Orbit Timed Mocks & External Mocks, and collapsed attempt history. |
| 8 | **P1** | `/brain/` AI Tutor | 4 crowded selects above the question box including a huge 265-concept `<select>`. | Put **prominent question composer first**, searchable `<input list>` concept picker (`datalist`), 4 quick-action chips (`Explain My Mistake`, `Teach From Basics`, `Give Me Practice`, `Plan 2 Hours`), and moved Language/Mode/Depth inside **Advanced options**. |
| 9 | **P1** | `/mocks/` Hub & Result | Supply card crowded hero row; irrelevant chapter/custom fields always visible; raw labels (`low_sample`, `suspected_misconception`). | Dynamic mode-driven JS form disclosure, collapsed supply/historical/rules accordion, and student-friendly `|friendly_label` translations across Hub & Result reports. |

## Remaining Honest Non-UI / Deferred Items
- `228` thin question explanations (`<40` chars) & `268` draft docs lacking explicit worked-example headings (academic content phase — intentionally NOT altered during UI polish).
- `study_question.kind` tags all `11,438` originals as generic `'Single MCQ'` in DB (deferred content metadata audit).
- `0` specialist-approved questions and `0` verified official NTA/CBSE final keys (unchanged).

## Local Before/After Screenshot Artifacts
Saved (Git-ignored) under `.audit/phase52/before/` and `.audit/phase52/after/`:
- `overview_{1440_dark,390_light}.png`
- `planner_{1440_dark,390_light}.png` + `planner_preview_1440_dark.png`
- `review_{1440_dark,390_light}.png`
- `progress_{1440_dark,390_light}.png`
- `brain_{1440_dark,390_light}.png`
- `mocks_{1440_dark,390_light}.png`
