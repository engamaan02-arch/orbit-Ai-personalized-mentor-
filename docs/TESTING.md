# Verification · 26 December 2026

Use the project virtual environment. Use a disposable workspace for browser rehearsals. Django creates a separate test database. The migration regression starts a subprocess with a separate in-memory database.

```sh
source .venv/bin/activate
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test -v 2
ruff check study config
ruff format --check study config
node --check study/static/quiz.js
```

For optional Playwright coverage with installed Chrome run

```sh
python -m pip install -r requirements-browser.txt
python manage.py test study.browser_checks -v 2
```

The browser suite uses StaticLiveServerTestCase with synthetic accounts. It runs separately from the default suite. Each run launches headless Chrome at 1440×900 and 390×844. It checks login, selection and confidence after refresh, offline clear and reconnect, failed fetch and retry, two-tab conflicts, saved session resume, a dropped acknowledgement, comparison in a new tab, close warning, losing an unsaved clear on close, grading, fresh retest and Today. The small viewport is a desktop browser simulation.

## Results
- Baseline 14 passing tests. Original Ruff checks already passed on this checkout.
- Final 27 Django tests and two browser cases passed. Django checks, migration drift, Ruff and JavaScript syntax checks passed.
- Reproduced cross-issue resolution and replacement of the first failed link. Regression covers two confirmed causes, isolated targeting, guess, skip, duplicate, recurrence, controlled dates, delayed pass and failure. Additional checks cover permission boundaries, export, deletion, family exclusions and backup restoration.
- Both invalid completed mocks were accepted before validation. Tested dates separately from additive totals, including partial and negative scores.
- Original first diagnostic, retest and delayed positions were B, C and A across subjects. Fixed permutations test canonical grading, swap, clear, review and export. Static positional items retain original order.
- Before the CSS fix Chrome displayed the hidden retry button. The browser suite now checks visibility and submit protection.
- Previously a zero override disappeared on logout. Test coverage includes reset, buffer and date rollover. Today query count on a fresh profile was 14 then 68 at 3 and 30 concepts. Both sizes now require 13 queries in this fixture.
- A disposable 0001 SQLite database with 24 samples, four attempts and two issues upgraded through 0004. All four retained identity order and both legacy snapshots were present. Seed repeated twice with 24 questions and SQLite integrity ok. The automated migration fixture also checks legacy fields and unknown shuffle eligibility.

## Phase 3A · 26 December 2026
Before changes, 27 Django and two Playwright tests passed. After changes, 50 Django and three separate Playwright cases passed with zero failures. Checks passed for Django, migration drift, Ruff lint and formatting, and Node syntax on quiz.js and math.js. The test_upgrade rehearsal now passes through 0004, including nonidentity option order and zero availability, before 0005. A previously populated disposable SQLite file also upgraded with 24 demo questions and four historical attempts. No personal migration.

study/test_content.py covers preview and import, rollback, validation, duplicate screening, source revocation, permissions, manual drafts, exports, hidden keys, workspace/family isolation, correction, invalidation, tampered confirmation, grade history, unrelated records and coverage filters. The additional Playwright case imports a synthetic JSON file as staff, approves it, renders a fraction, square root, chemistry and table, submits a deliberately miskeyed answer on a phone viewport, confirms a correction as staff and reloads the corrected student result. Existing desktop and mobile autosave cases remain intact.

### Reproduce the benchmark
Run `python -m study.benchmark` from the root in the virtual environment. It uses an isolated in-memory SQLite database. After timing real candidate inserts, the harness marks synthetic rows approved in memory only to time selection independently of manual decisions. Timings include fixture preparation for inserts. Each measurement is one local run, with Django test client requests and a single concept. Counts are SQL queries per operation.

|Total versions|New rows and time|Search page 2|Coverage|Reviewed queue|Duplicate preview, 100 rows|
|---:|---:|---:|---:|---:|---:|
|100|100 in 0.015 s|10.6 ms / 9|5.7 ms / 24|2.4 ms / 4|6.9 ms / 6|
|1,000|900 in 0.114 s|9.7 ms / 9|6.5 ms / 24|2.5 ms / 4|6.9 ms / 6|
|10,000|9,000 in 1.083 s|10.9 ms / 9|27.4 ms / 24|5.0 ms / 4|8.9 ms / 6|

Each search returned 40 selectable rows on page two. The largest insert used nine batches. Coverage includes filtered counts and concept gaps. Results do not measure network throughput, concurrent students, indexing on PostgreSQL or mass regrading.

## Phase 3A.1 · 26 December 2026

SQLite integrity and foreign key checks passed for the original, backup, restored copy, rehearsal and upgraded database. All original row keys and field values matched, including accounts, question versions, canonical answers, option orders, evidence, revision dates and mistake history. Checked demo source flags, identifiers, recomputed fingerprints, default fields and workspace membership. All five local submissions used identity order. Shuffled history was covered by the synthetic migration and regrading tests. Local mock and availability tables were empty.

The isolated suites passed 50 Django and 3 Chrome tests with zero failures. Regular Django checks, migration drift, Ruff lint and format, and Node syntax checks on quiz.js and math.js passed. Deployment checks reported the five local settings warnings in KNOWN_ISSUES.md.

A separate Django client check on an in-memory copy of the upgraded database returned HTTP 200 for login, Today, Practice, Review, Progress, the staff question list, import, academic sources and coverage. The student was redirected away from the staff list. Staff access used a temporary account on that copy only. The live loopback server redirected an anonymous request to login and returned HTTP 200.
