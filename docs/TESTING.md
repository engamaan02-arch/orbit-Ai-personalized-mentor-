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
