# 25 December 2026 · First demo learning loop
- Phase 0. Read both PDFs, installed Django 5.2.20 in .venv and added repository guides, environment sample, requirements and ignore rules.
- Phase 1. config, study/models.py, migration 0001, admin, management commands and templates implement private authentication, profile and dashboard. Migrated local SQLite and seeded 24 demo items twice without duplication.
- Phases 2–3 subset. study/views.py, engine.py, static assets, templates and tests deliver one-question attempts, confidence, autosave, evidence, notebook, correction, fresh retest and delayed checks. Early Phase 4 support includes time changes and manual mocks.
- Verification. Fixed registration and shared title errors. 12 Django tests passed. No pending migrations. SQLite initial backup restored in memory with 24 questions and integrity ok. A separate in-memory backup test recovered a submitted answer and its mistake. The local student account awaits a password via manage.py changepassword student. No connected browser available. No live student usage, AI key, academic validation or deployment.
- Next. Rehearse the browser flow, add reviewed imports with key correction replay before using student evidence. Then extend planning and coaching. See KNOWN_ISSUES.md and FEATURE_TRACKER.md.

## Local inspection audit
Original 12 tests passed. Added two session and failed-retest regression tests, reproduced stale retest status, fixed it in study/engine.py and verified 14 passing tests. Added retry on autosave failure in quiz.js and quiz.html. Locked existing concept identifiers and versions in admin.py. No missing packages or pending migrations. Live HTTP verification passed using a disposable user. The separate nonstaff demo login has a local password in ignored .env.demo (mode 0600). Student login unchanged. Browser unavailable. Next verify rendering and real JS interactions before advancing Phase 3.

## 26 December 2026 · Independent technical audit
Read Orbit_Next_Codex_Prompt.md and preserved the working tree. Reproduced shared issue resolution, mock validation gaps, predictable option positions, visible hidden retry, session-only capacity, unused samples, ambiguous counts and query growth on synthetic fixtures. Ruff was already clean at baseline.

Updated study/models.py, migrations 0002–0004, engine, views, sample seed, templates, CSS and JavaScript. Each corrective attempt now preserves its target and outcome. Added mock validation, stable per-attempt display order, conflict comparison, guided practice, an uncertainty check, persistent daily capacity and batched reads. Added study/tests.py regressions, test_upgrade.py and optional browser_checks.py with requirements-browser.txt. See TESTING.md for commands and measurements.

14 baseline tests passed. Final 27 Django and two Chrome cases passed. Today query counts went from 14/68 to 13/13. Migration and repeat seed verified on disposable data only. Personal DB deliberately left unmigrated. Follow DEPLOYMENT.md before using current code with it. No new official content, runtime AI or hosting. Next milestone remains reviewed imports and corrected-key replay.

## 26 December 2026 · Authorized local upgrade
After explicit authorization, stopped the old server and verified a timestamped SQLite API backup and an independent restore. Rehearsed 0001 through 0004 on the restored copy, then applied the same plan locally. All prior row values, historical outcomes and links matched the backup. Integrity and foreign keys passed. No personal data was reset or seeded. 27 Django and two Playwright cases passed, along with Django, Ruff and JavaScript checks. Five deployment-only warnings remain for local HTTP and debug settings. No feature work started.

## Phase 3A · 26 December 2026
Implemented bank metadata and source permissions, CSV/JSON templates, bounded previews and committed batches, administrator decisions and version history, staff coverage and duplicate screening, workspace-aware selection and audited key corrections or invalidation. Vendored KaTeX 0.16.47 for local math and chemistry. No authorized academic bank, runtime AI or external deployment added.

Changed study/models.py, migration 0005_content, admin, views, engine, templates, static assets, commands and tests. Added study/validation.py, imports.py, content.py, regrade.py, bank_views.py, benchmark.py, template filters, examples and guides. Browser rehearsal uncovered a missing demo source after test database flush. The seed command now safely creates the source when absent.

Baseline 27 Django plus two browser checks. Final 50 Django plus three Chrome checks passed. Ruff, Django checks, migration drift and both JS syntax checks passed. Performance fixtures through 10,000 records ran in memory. Details are in TESTING.md. Verified personal migration list read-only through 0004. New schema applied only to disposable databases. Next step is separately authorized backup, rehearsal and upgrade before personal use. Then curate a small rights-cleared, independently reviewed inventory. Phase 3B has not started.

### Completion handoff
Phase 3A engineering acceptance recorded as 53 passed and 0 failed on disposable data. This documentation pass reused existing results. No test rerun, personal migration or Phase 3B work. The last recorded personal schema is 0004. For Phase 3A.1, obtain explicit migration authorization, follow DEPLOYMENT.md, verify historical records, then exercise the staff workflow at /admin/study/question/ with permitted, independently reviewed material. Keep the 24 demo items unverified.

## Phase 3A.1 · 26 December 2026

Stopped the old server and confirmed only study.0005_content was pending. Created a private timestamped SQLite API backup and restored it to a temporary database. Rehearsed the migration, compared all prior fields and rows, then upgraded the unchanged local 0004 database under explicit authorization. Integrity, foreign keys, historical grades, attempt links, progress evidence, demo separation and migration history passed. No migrations remain. The 24 samples remain unverified.

All 50 Django and three Chrome tests passed. See TESTING.md for route checks and KNOWN_ISSUES.md for five local deployment warnings. Updated the migration guidance and project records. Application code and assets were unchanged. The local server reached login on port 8000. Academic acceptance with independently reviewed material remains open. Phase 3B awaits direction.
