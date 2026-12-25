# Orbit NEET 2027 | Fix the learning records before expanding

Work in the existing NEET-AI repository on my Mac. Implement the changes below now in small, testable steps. Read AGENTS.md, docs/PROGRESS.md, docs/FEATURE_TRACKER.md and docs/KNOWN_ISSUES.md first. Check git status and preserve all existing work. The findings below refer to the 26 December review snapshot. Reproduce them against the current version and keep any fixes already present.

Keep Django, templates, SQLite and the current Orbit layout. Use the project environment. Keep tests and browser rehearsals on disposable databases with synthetic users. Do not reset, reseed, export or migrate my personal database automatically. Write and test forward migrations on a disposable copy, including migration from 0001. Document the exact backup and local migration steps. Do not publish, add paid services or connect runtime AI in this task.

## 1. Protect the history of each correction

In study/engine.py grade() and study/views.py start(), inspect updates scoped only by user and concept. Reproduce this sequence in a regression test.

- Miss the Ohm’s law diagnostic. Tag it Question misreading.
- Miss the first retest. Tag that miss Unit conversion error.
- Pass a new retest and then its delayed check for just the second issue.
- Previously both reasons were marked resolved and the first failed retest link was replaced.

Persist the targeted issue when scheduling or starting a corrective check. Record the sequence of links and outcomes without overwriting prior evidence. Validate owner, concept, scope, question family and stage on the server. Use an explicit issue target or confirmed group. An unrelated issue must remain actionable even if the most recent concept attempt passed. Preserve the original snapshot and old links as legacy evidence without guessing missing history.

Test multiple causes, failures, guessed answers, unanswered and duplicate submissions, independent success, delayed pass and delayed failure. A recurrence of the same issue should have one actionable entry with its full event history, including each wrong answer. Preserve the current correct handling of duplicate submissions and user isolation. Include the new history in the user's data export.

## 2. Fix external mock data quality

Improve Mock.clean() and form error display. Reject future dates for completed mocks using the local date. Reject totals that disagree with three provided subject scores when the form represents an additive test. Keep partial splits valid. Keep legitimate negative scores and a positive maximum. Do not hard-code official NEET rules. Test the date and score errors separately. A 90/100 result with 10, 10 and 10 must show a clear error. Do not silently modify existing records.

## 3. Prevent answer-position shortcuts

The first diagnostic, retest and delayed check currently repeat B, C and A respectively across all three subjects. Randomize the presentation order once at creation of each new shuffle-safe attempt. Persist the permutation, keep canonical option identity for grading, and preserve the display order through autosave, refresh, resume, review and export. Migrate existing attempts to their original order. Exclude position-dependent questions from shuffling. Do not send solutions, keys or correctness to the client before submission. Use deterministic test fixtures to verify permutations, including clearing and swapping options. Avoid probabilistic assertions. Update any existing test helpers to answer by choice identity.

## 4. Make saving understandable and recoverable

In study/static/study.css, study/static/quiz.js and study/templates/quiz.html, fix the visible Retry save button beside Ready and Saved. A targeted #retry[hidden] rule can address the CSS override. Keep retry hidden during healthy saves and stale-tab conflicts. Show it for a recoverable failure only. Set a clear pending state, prevent final submit while dirty, and warn before navigating away with unsaved changes. Keep existing conflict protection. Define what happens when a save reaches the server but the acknowledgement is lost. Offer a safe reload and comparison if needed. Never silently replace newer data.

Run a real browser check at 1440×900 and 390×844. Check saved answer and confidence after refresh, offline clear and reconnect, failed fetch, retry visibility, two tabs, reload and resumed session. Test closing the tab after a failed request. State any limits on unsaved work. Do not claim offline persistence unless demonstrated.

## 5. Improve practice and planning without inflating mastery

- Keep the 24 samples explicitly unverified. The current queue skips Guided items and the second diagnostic. Use guided questions for optional corrective practice and a fresh diagnostic for uncertain evidence where appropriate. Never count guided responses as independent. Keep retest and delayed items reserved. If fresh items run out, surface the gap and offer another useful action without silently recycling a question.
- Persist today’s free-minute override by student and local date. Support zero, logout/login, reset, midnight rollover and the 20% buffer. Preserve the original profile default.
- Replace 0/0 with No independent checks yet. Separate an unresolved issue from one awaiting a delayed check. Show the confirmed due date. Explain that language is a preference until translated content exists.
- Measure SQL query growth for Today. A review fixture with 3 concepts used 14 queries and adding 27 empty concepts produced 68 queries. Batch history and eligible item reads, preserve eligibility and priority, and add a query-growth regression test.

## 6. Verify before handoff

Run the baseline and final suite, add regression tests for the fixes and correct the Ruff import and formatting issue in study/tests.py. Run the following in the project environment.

    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test -v 2
    ruff check study config
    ruff format --check study config
    node --check study/static/quiz.js

Use a disposable migrated database to verify the sample seed is repeatable. Exercise the intervention and retention path with a controlled date in tests. Run browser tests using Playwright if available and record any checks you could not execute. Update progress, feature tracker, known issues and testing docs accurately. Do not mark full requirements complete based on a subset.

End with a concise Hinglish report covering changed files, findings fixed, before/after test results, outstanding limitations, backup and migration commands, and how I can verify the fixes in my browser. Keep the next reviewed-content import and corrected-key replay milestone separate.
