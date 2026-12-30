# Final Student Launch Checklist (Private Two-Student Pilot)

Date: 30 December 2026  
Production URL: `https://orbit-ai-personalized-mentor.onrender.com`  
Spend Target: **₹0** (Render Free + Supabase Free + Offline Deterministic AI)

## 1. Pre-Deploy Engineering Verification
- [x] Zero new Django migrations (`study.0015_mock_engine` unchanged on both local SQLite and live Supabase).
- [x] `ruff check` passed (`0` errors) on all Phase 53 Python files.
- [x] `node --check` passed (`3/3`) on `orbit-ui.js`, `mock_exam.js`, `math.js`.
- [x] Fail-closed test database isolation (`config/test_guard.py`) active.
- [x] Safe append-only question reporting (`study/reporting.py`) compatible with least-privilege `orbit_runtime` (`INSERT`/`SELECT` on `study_learningevent`; zero mutation of immutable `study_question`).
- [x] Full SQLite + PostgreSQL `17.12` regression suites (recorded in `docs/PHASE_53_ACCEPTANCE.md`).

## 2. Manual Release Steps (Owner Action Required — Not Auto-Pushed)
- [ ] Review `git status` & `git diff` (ensure zero `.env*`, `.audit/`, `backups/`, or `db.sqlite3` files are staged).
- [ ] Commit and push Phase 53 to `origin/main` (exact commands provided in handoff).
- [ ] Confirm Render Free auto-deploys the new commit cleanly (`build.sh` → `start.sh` → healthy HTTP 200).
- [ ] Run a quick authenticated smoke check on the **isolated `amaan` QA account only**:
  - Open `/` (`Today`), `/progress/`, `/analytics/`, `/mocks/` (verify `baseline_180` option appears).
  - Verify `POST /report-question/` on an attempted question returns cleanly and does not alter `question.key`.
  - Confirm `ORBIT_AI_MODE=offline` keeps external API calls blocked (`₹0`).

## 3. Before Handing Over to Areeba
- [ ] Provision Areeba's real non-staff isolated student account separately via the secure interactive `orbit_migrator` command (do **not** reuse `amaan` QA attempts or import Demo history).
- [ ] Confirm `Preview` workspace access + honest provisional/unreviewed banners are visible.
- [ ] Remind Areeba of the three real content caveats:
  1. Questions are original Orbit `Preview` items (`0` specialist-approved yet).
  2. Official NEET 2027 bulletin & official NTA final PYQ keys are not yet published/acquired (`0` playable PYQs).
  3. Reported question issues are audited manually — canonical answer keys never auto-change.
- [ ] Keep **zero** paid subscriptions, paid domains, or external LLM keys enabled unless explicitly authorized later.
