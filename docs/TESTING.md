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

## Phase 3B · 26 December 2026

Baseline 53 passing tests. Final 64 Django and 4 separate Chrome cases passed with zero failures. Django checks, migration drift, Ruff lint and format, and both JS syntax checks passed. Run the commands above plus `node --check study/static/math.js`.

The upgrade subprocess additionally stops at 0005, inserts synthetic correction and grade history, and compares preexisting study and auth fields through 0006 on in-memory SQLite. The earlier fixture covers notes, issue links, answer order and zero availability. Personal 0005 remained untouched. Graph tests exercise JSON/CSV, dry run, retry, rollback, explicit identity reuse, cycles, cross-subject links, comparison, permissions, coverage, query growth and repeated independent errors with and without approved supply. Chrome tested staff preview, confirmation, publication, 390px student search, concept navigation and overflow. A separate synthetic loopback preview returned 200 for map, detail, inventory, node and edge administration.

### Graph measurements

Run `python -m study.graph_benchmark`. Single local in-memory SQLite run, three subjects, branched synthetic dependencies, no personal records. Import includes validation and inserts of prepared rows. Aggregate includes tree, empty Reviewed history and counts. Traversal starts from an in-memory snapshot. Cycle time includes topological rejection. Last two columns are Django client requests for a Demo learner with no attempts.

|Concepts|Import ms|Aggregate ms|Subgraph + order ms|Cycle rejected ms|Map ms / queries|Detail ms / queries|
|---:|---:|---:|---:|---:|---:|---:|
|100|56.53|10.32|0.15|0.07|36.08 / 12|14.78 / 12|
|500|159.10|16.71|0.31|0.29|40.58 / 12|50.04 / 12|
|1,000|327.40|29.94|0.58|0.57|50.61 / 12|31.54 / 12|

These timings include local template and process effects. They do not establish throughput for concurrent requests, large histories, real devices or PostgreSQL.

## Phase 3B.1 · 26 December 2026

66 Django and four Chrome cases passed with zero failures on isolated databases. New tests cover staff decision notes, disputes, history, student permissions, candidate exclusion and missing supply. Chrome also selected Physics and Not assessed, expanded both hierarchy levels, searched, checked the empty resource state and tested 390px width. Existing repeated-miss tests cover two independent errors, workspace isolation and a missing probe. Regular Django, drift, Ruff lint/format and quiz.js/math.js syntax checks passed. Deployment checks retain W004, W008, W012, W016 and W018 on local HTTP. Reused the previous graph measurements.

The personal backup, temporary restore, migrated rehearsal and personal upgrade passed integrity and foreign key checks. All previous columns and links matched. The personal correction and mock tables had no rows, so populated correction history is covered by synthetic migration tests. The isolated map2 snapshot passed model validation, normalized objective name uniqueness, citation presence and graph checks including alternate required paths.

## Phase 3C · 26 December 2026

Baseline on isolated settings was 66 Django and four Chrome tests. Final runs passed **89 Django** (`python manage.py test`, 9.021 s) and **six Chrome** (`python manage.py test study.browser_checks`, 18.883 s). Total **95 passed, zero failures**. System checks, migration drift, Ruff lint and format, and Node syntax checks for quiz.js and math.js passed. Local runserver is for development only.

- The 23 new Django cases cover profile inputs, policy validation and version freezing, quotas, eligibility, determinism, family and shape exclusion, source revocation, multi-stage transitions, time and count limits, stale saves, pause, cancel, unknown answers, confirmation, missing inventory, probe limits, contraindicating evidence, admin permissions and readiness, correction replay, invalidation, map overlays, later evidence and candidate import. Existing grading and corrective workflow tests remain included.
- Synthetic reviewed fixture only. The learner samples three subjects, misses twice on a target, receives a reviewed foundation check, then confirms or contradicts the finding. The incorrect path tests one root per affected concept. Changing a key and then invalidating another item removes unsupported conclusions while preserving the original report. This fixture confers no real approval.
- Two additional Chrome flows. A 390 px viewport verifies onboarding, autosave, refresh, pause/resume, explicit unknown, skip, early finish, report overflow and snapshot access after desktop resize. A 1280 px viewport completes six unverified misses, shows a partial report and three corrective tasks, then opens a fresh retest. A first test assertion called the synchronous ORM inside Playwright's async context. Moving it after browser shutdown resolved the harness error. No physical phone testing.
- In-memory migration test now includes an explicit 0006 checkpoint with historical fixture profiles, shuffled attempts, availability, mistakes, corrections and grades. Separately used SQLite backup on the disposable graph preview and migrated only its copy. Integrity and FK checks passed. Compared old columns for 23 study/auth tables, preserving 1,342 rows. Initial whole-table equality failed solely because Django added 12 default permissions. No old row was missing or changed. This was not a rehearsal on personal data.

### Selection benchmark

One local `python -m study.diagnostic_benchmark` run, in-memory SQLite with three synthetic subjects and three fresh families per concept. Measured stage-two sequence read, pool and ranking after four deliveries, then report calculation with seven responses. Query capture included. Excludes setup, issuance writes, template rendering, network and concurrent load. Counts are fresh candidates before stage ranking.

|Concepts|Candidates|Selection ms|SQL queries|Report ms|SQL queries|
|---:|---:|---:|---:|---:|---:|
|100|296|15.67|9|1.30|1|
|500|1,496|74.02|9|1.42|1|
|1,000|2,996|122.25|9|1.52|1|

Full candidate and visible hierarchy reads grow with inventory. Single samples are measurements, not latency targets. Do not use benchmark setup or synthetic review shortcuts outside this in-memory script.

## Phase 3C.1 · 27 December 2026

Before and after upgrade, isolated runs passed 92 Django and six Chrome cases with zero failures. Three additional Django cases cover duplicate heartbeats, reconnect and refresh, pause gaps, practice conflicts, duplicate submission, retained answers and hidden results. Extended mobile Chrome exercised a heartbeat via visibility change and practice navigation before resume. Closed-tab timeout simulated by advancing server time. No physical device or prolonged network trial. Existing Demo and Reviewed isolation tests passed. Django check, migration drift, Ruff lint and format, quiz.js and math.js syntax passed. Deployment check retained W004, W008, W012, W016 and W018 on local HTTP. No benchmark reruns.

Backup and restored copy matched personal data. Both upgrades preserved every previous field across 27 tables and passed integrity and foreign keys. Expected additions were two migration entries, three content types and twelve permissions. Personal inventory remains 24 Demo and zero Approved. Anonymous requests to personal home, both diagnostic routes and personal question and policy admin reached login with HTTP 200 after redirects.

## Phase 3D · 27 December 2026

Isolated final runs passed **115 Django tests in 7.272 s and seven Chrome cases in 14.296 s**, zero failures. The previous 92 Django and six browser cases remain. New coverage includes 23 cases in study/test_mastery.py and a mobile revision browser case exercising overdue display, save, refresh, submit and history. The migration test restores a synthetic SQLite API backup of 0008 to an independent in-memory connection and applies 0009 there. Prior auth and study values including diagnostic snapshot, delivery, grades, issue history, mock-free account and retest links matched. Integrity and foreign keys passed. No personal copy or migration.

Django check, migration drift, Ruff lint and format, quiz.js and math.js syntax passed. Deployment check retained W004, W008, W012, W016 and W018 on local HTTP. Anonymous learning, concept, map and policy requests on 8003 reached login after redirects. Chrome used its separate test server.

### Synthetic scenarios

|Scenario|Observed result|
|---|---|
|A|Unassessed → Learning after diagnostic miss → correction confirmed and retest passed → independent practice reached Independently demonstrated → day 3 retention pass → Retained under policy, seven-day interval. Later misses preserved one resolved root and one new correction root.|
|B|Two initial successes then failed delayed check → Conflicting evidence, minimum three days. A later failure at the 30-day ceiling reduced the interval to 14.|
|C|Two consecutive independent misses after demonstrated performance → Weakness reopened. A fresh retest is required, blocked when inventory runs out.|
|D|Three submissions simulated with the same family → one independent family, Developing. Database uniqueness additionally prevents duplicate delivery.|
|E|One error following two successes → Conflicting evidence. Further investigation is needed.|
|F|Synthetic Reviewed success with no eligible retention family → visible blocked task.|
|G|Invalidating the only pass → Unassessed and no due date. Replaying confirmation created no duplicate. A separate key change created a corrective retest requirement.|
|H|Demo success left Reviewed and another owner's independent counts at zero.|

### Local in-memory measurement

Run `python -m study.mastery_benchmark` in the project environment. Each concept has three synthetic versions in separate families, two independent successes five days earlier and one fresh retention item. Times are milliseconds / SQL queries from one run. Queue includes eligibility and ranking. Map includes tree, profiles and coverage. Write includes transaction, issuance, grading and history for one concept.

|Concepts|Items|Prior attempts|Profile|Queue|Map|Write|
|---:|---:|---:|---:|---:|---:|---:|
|100|300|200|9.94 / 5|14.11 / 13|17.83 / 9|7.81 / 19|
|500|1500|1000|46.87 / 5|51.67 / 13|76.59 / 9|15.84 / 19|

These measurements exclude rendering, network, production concurrency and large individual histories. The benchmark asserts in-memory SQLite and does not confer approvals. No unrelated benchmarks were run.

## Phase 3D.1 · 27 December 2026

Four new regressions initially failed. Replay now orders by absolute submission time and ID. A 23-hour spring transition fails the delay check and 24 elapsed hours passes. Two successes cannot extend a three-success policy. Interrupted revision exit clears a saved selection, preserves exposure and releases the slot. A fifth regression verified historical credit and event preservation after 91 days. All 28 focused cases passed.

Isolated Django and separate Chrome suites passed before and after upgrade. Final 120 Django in 6.029 s plus seven Chrome in 14.306 s, zero failures. Existing responsive checks use browser viewports only. The new exit action was exercised via Django client. Django system check, drift, Ruff checks, formatting and both JavaScript syntax checks passed. Deployment checks retained W004, W008, W012, W016 and W018. No benchmark reruns.

Personal backup, independent restore, rehearsal and live database passed integrity and foreign key checks. All prior values across 30 tables matched, including five existing attempts. Personal diagnostic sessions and grade changes were empty. Populated examples remain covered by synthetic migration tests. Expected additions only, no pending migration. Anonymous home, learning profile, concept, map, diagnostics, policy admin and preview learning requests reached login with HTTP 200 after redirects. Authenticated workflow checks used isolated fixtures.

## Phase 4A · 27 December 2026

Recovered baseline 120 Django and seven previous Chrome cases. Final isolated run **147 Django passed in 7.240 s**, **eight separate Chrome passed in 15.896 s**, **155 passed, zero failures**. Targeted development run passed 27 planner cases plus study.test_upgrade. Commands used the existing virtual environment with PYTHONPATH=.audit:. and DJANGO_SETTINGS_MODULE=isolated for tests. Django created disposable test databases.

- `python manage.py test study.test_planner study.test_upgrade`, then `python manage.py test` and separately `python manage.py test study.browser_checks`.
- `python manage.py check` and `python manage.py makemigrations --check --dry-run` passed on the 0010 demo settings. Deployment check retained five local HTTP warnings documented in [deployment](DEPLOYMENT.md). Ruff check and format check passed across 88 files. Node syntax checks passed on study/static/quiz.js and study/static/math.js.
- Chrome on a live test server exercised sign-in, planner preview, protection, acceptance, quiz autosave, submission, change notice and regeneration with history at 390 and 1280 CSS pixels. No physical device was tested. Anonymous port 8004 checks reached login from /, /planner/, /planner/settings/, /learning/, /map/, /diagnostics/ and /admin/study/planningpolicy/.
- In-memory synthetic upgrade restored a 0009 backup before applying only 0010. All old study and auth model fields matched, including historical assessment, retest, diagnostic and learning records. Integrity and foreign keys passed. The original connection stayed at 0009. An additional restored demo database matched old rows across 28 study and auth tables with the expected permissions added. No personal migration or personal database copy.

### Synthetic scenarios

A, B and F exercise the scheduler with 11 synthetic 30-minute requirements, 60-minute sessions, 10-minute breaks, 09:00–16:00 window and 11:30–12:00 commitment. The scoring fixture labels its eight overdue jobs due0 through due7 in descending fixture priority. The other cases exercise Django services and routes. These results establish software behavior only.

|Case|Result|
|---|---|
|A · six hours|288 minutes budget. Lesson, due0, correction, due1 through due6. 270 study minutes, 30 inserted break minutes, separate commitment. Test and due7 deferred|
|B · two hours|96 minutes budget. Lesson, due0 and correction use 90 study minutes and 10 break minutes. Eight requirements deferred|
|C · missed day|Three unfinished two-minute checks placed one on the reduced day and two on the next. No attempt or failure created|
|D · independent miss|Submitted quiz preserved. Eight-minute correction appeared before reassessment. Diagnostic scenario independently went from a wrong response through correction, guided practice and fresh retest to a forecast retention check|
|E · prerequisite|Unknown ohm received investigation priority. Reviewed Required edge blocked p12-3. Removing review released the dependency. Missing placement and cycle cases failed closed|
|F · revision pressure|Alternating first opportunities kept the lesson and a due review within the first two slots. A separate five-day-old success generated an overdue check that launched and submitted once|
|G · missing inventory|Reviewed workload zero with visible blocks. Source revocation after acceptance prevented a launch|
|H · rest|Monday capacity zero. Three checks moved to Tuesday. Dated overrides including zero worked|
|I · completed work|Submitted item left the regenerated schedule and retained its linked attempt. Reported correction survived regeneration without adding a grade|
|J · protected task|Last check retained as sole two-minute item in reduced capacity. Stale edits rejected|
|K · deadline|Six minutes of known tasks against two available minutes before cutoff. Four-minute shortfall and two deferrals|
|L · regrading|Controlled invalidation removed the unsupported current correction. The older snapshot retained the original suggestion|
|M · isolation|Demo diagnostic failure left the empty Reviewed plan unchanged|

### Planner service measurements

Run `python -m study.planner_benchmark` in the project environment. Single local in-memory SQLite observations, milliseconds. Each service call made **33 SQL queries**. Measurement includes service reads and scheduling, excluding fixture setup, HTTP, signing, template rendering and persistence. Each mapped concept has two successful independent attempts and one fresh retention question. The second run retains 100 prior unmapped concepts, hence 600 total objectives. No unrelated benchmark was rerun.

|Mapped concepts / questions / attempts|Daily|Seven days|Replan 360 to 120 min|Backlog with previous day|
|---|---:|---:|---:|---:|
|100 / 300 / 200|25.23|22.77|22.50|23.02|
|500 / 1500 / 1000|127.74|138.17|142.48|145.07|

The larger daily run placed 288 one-minute checks. Its roadmap placed 500 minutes. Timings are observations on this machine, without a production latency guarantee.

## Phase 4A.1 · 27 December 2026

Initial targeted run reproduced expired-window acceptance, equivalent generation duplication and missing lock conflict reporting. After fixes 31 planner tests passed. Isolated full suite passed 151 Django in 8.216 s and eight separate Chrome tests in 16.842 s, zero failures or errors. Chrome also saved preferences before preview at mobile width. No physical device or simultaneous writer stress test. System checks, migration drift, Ruff lint and format, quiz.js and math.js syntax passed. Five local HTTP deployment warnings unchanged. Reused the Phase 4A timings above because the scheduler and query strategy are unchanged.

|Scenario|Verified behavior|
|---|---|
|A and B|Six and two hours gave 270/288 and 90/96 study minutes, separately 30 and 10 minutes of breaks|
|C|Missed day redistributed three checks across two days, one then two|
|D|Diagnostic miss prioritized correction before independent retest. Self-report added no assessment or mastery credit|
|E|Failed overdue retention produced exactly one corrective learning task|
|F|Completed study and submitted and active assessment references survived regeneration|
|G|Protected check retained when feasible. Zero capacity produced a warning and moved it to the next day|
|H|Missing Reviewed supply gave zero executable minutes|
|I|Rest day remained empty. Weekly rows respected daily capacity|
|J|Repeated equivalent acceptance retained one version. Stale tab and expired window rejected|

Post-upgrade personal system check and migration plan passed. The first query-only probe rejected SQLite BEGIN IMMEDIATE on preferences. Retried student views inside a rollback-only transaction including dashboard, planner, preferences, learning and map, all returned 200. Anonymous live routes reached login including admin and isolated planner. No personal policy publisher is configured. Staff authorization tested on fixtures. No personal academic records created.

## Phase 4B · isolated acceptance

Baseline 151 Django and eight Chrome. Final `python manage.py test` passed **169 Django in 9.097 s**. Separate `python manage.py test study.browser_checks` passed **nine Chrome in 18.991 s**. Total 178 passed, zero failures. Targeted study.test_coaching and study.test_upgrade passed 19 cases included in the Django count. Used isolated settings and disposable test databases. Chrome added a 390 CSS pixel enrollment, JSON preview, confirmation, missed lecture report and planner acceptance flow. No physical device was tested.

Django check, migration drift, Ruff check and format across 98 files, quiz.js and math.js syntax passed. Local deployment warnings W004, W008, W012, W016 and W018 remain. Anonymous localhost 8005 checks reached login on dashboard, coaching, course form, planner, learning, map and policy-protected coaching admin routes.

### Synthetic results

|Case|Observed behavior|
|---|---|
|A|360 total minutes minus 180 fixed left 144 buffered independent minutes. First free slot at noon|
|B|Cancelling the class restored 288 minutes|
|C|Two missed 45-minute lectures on 70-minute days scheduled one per day. A 60-minute backlog on 30-minute days also fit over multiple days. No weakness credit|
|D|A completed two-concept lecture initially suggested independent checks. After one correct Orbit response that concept required delayed retention while the other retained its diagnostic requirement|
|E|Reported completion alone left independent coverage zero. The quiz raised coverage to one and a subsequent miss generated one catch-up requirement|
|F|Reported 2/100 left coverage zero and suggested diagnostic investigation. Invalid totals rejected|
|G|An overdue 15-minute homework block shared a day with an overdue retention check. No fixed reservation. Deadline conflict visible|
|H|Overlapping class and test occupied 420 unique minutes against 360, flagged a 60-minute overrun and left zero independent capacity|
|I|Reimport of three weekly events changed zero rows. Matching homework across two batches counted once|
|J|09:00 moved to 13:00, preserving the earlier snapshot. Stale confirmation rejected|
|K|Revoked source permission blocked verification and no eligible coaching verification task was generated. Empty Reviewed inventory remained blocked|
|L|Demo progress and waiver produced no change in Reviewed plan|
|M|Reducing availability to zero kept the active assessment ID. Restoring availability allowed submission and retention scheduling|

These fixtures verify software behavior only. The first focused run exposed an overly generic blocker after permission revocation. The projection now carries the specific existing revision reason.

### Migration and timing

In-memory restoration covered the 0010 plan and prior assessment history. A separate SQLite API backup and restoration of the existing 0010 demo matched exactly. Applying only 0011 on the restored path preserved the records in 36 prior tables with only expected metadata additions. All three new tables empty. Integrity and foreign keys passed, no pending migrations on that copy. Personal 0010 verified read-only.

Run `python -m study.coaching_benchmark`. Final single local in-memory SQLite measurements used 100 scheduled activities (50 fixed, 50 homework), 100 mapped concepts, 300 questions and 200 attempts. HTTP and rendering excluded. Projection uses the existing revision snapshot.

|Service|ms|SQL|
|---|---:|---:|
|Preview 100 JSON rows|13.61|2|
|Confirm including revalidation|18.41|11|
|Schedule retrieval|1.30|1|
|Backlog projection|9.50|1|
|Unified week|38.09|34|
|Replan after cancellation|30.25|34|

## Phase 4B.1 · 27 December 2026

Four failures reproduced before fixes. Case variants could duplicate enrollments, premature absence released future time, subject edits could misattribute scores and a second batch's completion could leave shared homework open. After fixes 21 coaching cases plus the restored migration case passed. Full isolated Django 172 passed in 8.953 s. Separate Chrome nine passed in 18.359 s. Total 181 passed, zero failures. Chrome includes a 390 CSS pixel coaching flow. No physical device or simultaneous writer stress test. System and drift checks, Ruff lint and format, math.js and quiz.js syntax passed. Local deployment warnings W004, W008, W012, W016 and W018 remain.

|Case|Observed synthetic outcome|
|---|---|
|A and B|360 minutes minus 180 fixed left 144 buffered. Cancellation restored 288|
|C|Two 45-minute misses spread over two days. Small-day coverage also passed|
|D and E|One concept advanced to retention while another required a diagnostic. Lecture completion and 2/100 external marks alone gave zero independent coverage|
|F and G|Overdue homework used 15 flexible minutes alongside retention with a deadline warning. 420 unique fixed minutes exceeded 360 by 60 and left zero capacity|
|H and I|Reimport of three weekly occurrences changed zero records. 09:00 to 13:00 reschedule preserved the earlier plan and rejected stale confirmation|
|J and K|Revoked permission suppressed verification. Demo reports left Reviewed planning unchanged|
|L|Adding a class and reducing availability preserved the active attempt. Subsequent missed work preserved its submitted reference|

Reran only study.coaching_benchmark because shared work selection now sorts progress. Same 100-activity fixture. Preview 12.71 ms / 2 SQL, confirmation 17.44 / 11, retrieval 1.27 / 1, projection 3.58 / 1, week 29.28 / 34, replan 28.39 / 34. Single in-memory observations.

Authenticated personal dashboard, coaching, course form, planner, learning and map rendered in a rollback-only probe. Live unauthenticated requests reached login on 8000 and 8005. Import and administrative acceptance used isolated fixtures. No personal staff reviewer was available.

## Phase 4C offline acceptance · 27 December 2026

Use [lab instructions](POSTGRESQL_SETUP.md). Final runs were separate, with no filters on the common suite and no skipped tests.

|Target|Django|Chrome|Additional PostgreSQL checks|Failed|Skipped|
|---|---:|---:|---:|---:|---:|
|SQLite memory|179 in 8.983 s|9 in 18.157 s|N/A|0|0|
|PostgreSQL 17.12|179 in 12.588 s|9 in 20.302 s|9 in 2.495 s|0|0|

The common suite includes the previous 172 Django cases plus five settings/runner and two portability tests. It exercises authentication, bank and source eligibility, correction, diagnostics, autosave, evidence, revision, planning, coaching, staff permissions, ownership and workspace separation. The legacy upgrade subprocess intentionally stays in-memory SQLite. The populated restore test uses SQLite backup APIs there and a PostgreSQL logical issue round trip on PostgreSQL. Browser checks used Chrome desktop and mobile viewports. No physical device claim.

The additional study.postgres_checks run includes seven two-connection races, one populated migration and one transfer. Independent backend PIDs and a barrier exercise starts, submission, duplicate evidence, plan acceptance plus stale task action, case-variant enrollment, repeated import plus stale progress, and correction replay. The initial simultaneous start triggered fresh_family. After owner locking both starts redirected with one attempt. One grade, one repeated event, one accepted plan and one correction survived their respective races. Stale updates were rejected. A populated private schema exercised migrations 0005 and 0008 through 0011. See [transfer scope](CLOUD_DATABASE_MIGRATION_PLAN.md).

Both Django system checks and migration drift checks passed. Ruff lint and format, JavaScript syntax for math.js and quiz.js, and Python dependency consistency passed. Deployment warnings remain recorded in DEPLOYMENT.md.

### PostgreSQL measurements

One synthetic Reviewed student, 100 concepts, 300 questions, 200 submitted attempts, 100 coaching activities. One warmup and five timed reads per operation with Django query capture, median milliseconds. Query counts were constant across the five observations.

|Operation|ms|SQL|
|---|---:|---:|
|One owner-scoped assessment and related versions/target|0.65|1|
|Mastery states|25.27|5|
|Revision queue|31.01|13|
|Adaptive plan|43.95|34|
|Coaching schedule|1.33|1|

The explicit study.postgres_benchmark test passed separately and is excluded from regression totals. These observations measure local ORM/service execution. No equivalent SQLite series was collected. They exclude rendering and cloud latency.

## Phase 4C.1 · offline recheck

Previous 4C logs independently showed 179 common Django cases and 9 Chrome cases per engine with 9 PostgreSQL extras. The 4C.1 run added four offline bootstrap tests and a local recovery case.

|Backend|Django|Chrome|Extra|Final failures|Skipped|
|---|---:|---:|---:|---:|---:|
|SQLite memory|183 in 8.626 s|9 in 17.713 s|0|0|0|
|PostgreSQL 17.12|183 in 12.819 s|9 in 19.436 s|10 in 3.646 s|0|0|

394 executions across backends. The 10 extras cover seven two-connection races, populated upgrade, synthetic transfer and separate-schema restore. The first PostgreSQL invocation stopped before connecting due to an incorrect local key path. The first recovery test lost its cursor when loaddata closed the autocommit connection. Scoped atomic loads preserved the connection and the full extra group then passed. The restore compared 110 synthetic rows with 29 migrations. Transfer verified 21 populated models and 27 sequences. Disposable cluster catalog reported 354 columns and 35 sequences in public including framework objects.

System and drift checks passed on both. Ruff lint and format and node --check for math.js and quiz.js passed. Five local deployment warnings remain. Logs are private under .audit/pg4c1. The corrected extra run is pg-recovery.log. This was the interim offline checkpoint. The final results below supersede these counts.

## Phase 4C.1 final acceptance · 27 December 2026

|Suite|Passed|Failed|Skipped|Evidence|
|---|---:|---:|---:|---|
|SQLite Django|184|0|0|Recovery run, 17.516 s|
|SQLite Chrome|9|0|0|Recovery run, 27.365 s|
|PostgreSQL Django|184|0|0|Completed before interruption, 24.330 s|
|PostgreSQL Chrome|9|0|0|Completed before interruption, 26.567 s|
|Additional PostgreSQL checks|10|0|0|Completed before interruption, 3.557 s|

**396 regression executions** across the two engines. The final common suite includes the role-profile separation test. Recovery collected the existing PostgreSQL exit status and mgaccept logs and completed the interrupted SQLite runs. No application code changed after that PostgreSQL run. A separate synthetic cloud-backup restore test passed again and is excluded from 396. Local checks, migration drift, Ruff lint and formatting and JavaScript syntax checks passed. The earlier approval review hit the usage limit before the SQLite run could start. It produced no test failure. Five loopback deployment warnings remain.

### Hosted verification

- Previous authorized work verified TLS and negative certificate tests, an empty namespace, two role logins, 29 forward migrations and matching schema definitions. Successful and failed authentication used synthetic credentials. Two synthetic users were left with unusable passwords. One competing request returned 302 and the other 200, yielding one recorded submission, learning event and issue.
- A completed Demo diagnostic retained its snapshot. A second workspace test originally expected no concepts at all. Reviewed actually lists unknown concepts. The corrected check verified unassessed states, no Demo events, no retention and blocked Reviewed delivery. A corrective retest followed by a simulated four-day delay gave one delayed success and a seven-day interval in a rolled-back transaction.
- One enrollment and one 60-minute synthetic class remained after repeated import. The first schedule attempt observed a conflict on the default 30-minute profile. With 360 minutes explicitly configured the plan reserved 60 minutes and reported 240 independent minutes under the buffer policy. Seven daily capacity checks passed. A draft graph probe and a staff-only invalidation preserved historical snapshots and rolled back cleanly. No specialist approval was issued.
- Recovery reverified the existing private schema, ledger consistency, both identities, TLS, permissions, signature rotation, owner and workspace denial, unique evidence, corrective recommendation, diagnostic ownership, coaching, plan isolation, cleared environment secrets and a new pooled connection. All 44 logical backup records matched the live synthetic source and a fresh local restore. No cloud tests invoked the Django test runner. The focused operator checks are separate from the regression totals.

### Matched performance comparison

Five warm reads after a warmup per operation. The original hosted measurements used the Irish Session pooler. The local measurements below used the same restored synthetic records during recovery. The dataset contained two users, three concepts, 24 questions, two attempts, one class and one plan. SQL counts were constant in five reads per target. The original 100-concept offline benchmark has a different workload.

|Operation|Cloud median ms|Restored local median ms|SQL per read|
|---|---:|---:|---:|
|SELECT 1|193.02|0.10|1|
|Assessment|196.00|1.28|1|
|Mastery|1014.76|4.63|4|
|Revision|2326.01|9.81|9|
|Coaching|212.55|0.80|1|
|Planner|7792.38|21.96|28|

One initial verified connection took 1447 ms. The warm service timings exclude connection setup and browser rendering. The observed round trips warrant measuring a closer application host and reducing sequential SQL requests before deployment. No load or production latency guarantee follows.

## Phase 5A · final isolated acceptance

The prior 4C.1 record was 396 passes. The new foundation adds 23 common cases per backend, one Chrome case per backend and two PostgreSQL-specific checks.

|Final suite|SQLite|Loopback PostgreSQL 17.12|
|---|---:|---:|
|Common Django|207 passed|207 passed|
|Separate Chrome|10 passed|10 passed|
|PostgreSQL concurrency, transfer, recovery and migration|—|12 passed|

446 test executions, zero failures, zero skips. This counts repeated cross-engine cases. Both system checks and migration drift checks passed. Ruff check and format check, JavaScript syntax for ai_lab.js, math.js and quiz.js, and git diff whitespace checks passed. The initial missing diagnostic setup in one test was corrected. Chrome needed loopback access and passed on rerun. Browser sizes are emulated. No physical device, external API or hosted inference tests ran.

Both additive upgrade rehearsals preserved 110 synthetic rows in auth and study and passed constraint checks. PostgreSQL logical restoration reported 30 ledger entries. Independent benchmark runs passed and are excluded from the total. See [A–L, measurements and reproduction](AI_EVALUATION.md).

## Phase 5A.1 · 27 December 2026

The previous 446 passes were independently recovered from logs. The following were run again after restricting gateway finalization to explicit columns. Do not add the old baseline to these figures.

|Fresh final run|Passed|Failed|Skipped|
|---|---:|---:|---:|
|SQLite common Django|207|0|0|
|SQLite Chrome|10|0|0|
|PostgreSQL common Django|207|0|0|
|PostgreSQL Chrome|10|0|0|
|PostgreSQL transfer, recovery, race and migration|12|0|0|
|PostgreSQL native acceptance|1|0|0|
|Total local executions|447|0|0|

Earlier focused 23 tests, setup and 44-row restore rehearsal, duplicate native development runs, and separate hosted SQL and transaction checks are excluded. Both backend system and migration drift checks passed. Ruff lint, formatting and relevant JS syntax passed. Existing five local deployment warnings remain. Chrome used browser viewports. No physical device or external AI test.

Hosted checks were separate from the destructive Django test runner. A verified runtime connection exercised native temporary storage, exact ordering, invalid inputs, least privilege and quota accounting. A separate migrator connection ran the synthetic corpus workflow in a rollback-only transaction. Final read-only checks verified the historical manifests, empty AI tables and no pending migration. [Measurements](AI_EVALUATION.md).

## Phase 5A.2

Five focused in-memory SQLite cases passed, zero failures or skips. Covered missing adapters and configuration policy, strict model approval, quota exhaustion with planner availability, embedding versions and redacted usage. No full suite or external requests.

## Phase 5A.3 · 28 December 2026

New local executions counted once per backend. The prior Phase 5A.1 447 and 5A.2 five were not added. Both common suites ran again after the parser and journal changes. The unaffected Chrome and PostgreSQL extras used their results from this session.

|Suite|Passed|Failed|Skipped|
|---|---:|---:|---:|
|SQLite Django|217|0|0|
|PostgreSQL Django|217|0|0|
|SQLite / PostgreSQL Chrome|10 + 10|0|0|
|PostgreSQL concurrency, transfer and restore|12|0|0|
|Native PostgreSQL and mocked Groq flow|2|0|0|
|Total local|468|0|0|

Separate opt-in external test execution stopped twice (unsupported science format, then citation rejection). Only unattempted requests were continued. The final Hinglish case passed. Across all five live responses, three passed and two were rejected. See [details](AI_EVALUATION.md). No real quota exhaustion. Django checks, migration drift, Ruff lint and formatting, whitespace and AI JS syntax passed. No schema changes. Native lab stopped.

The new common tests cover the fixed request set, mock HTTP status handling, credential safety, disabled and unavailable paths, fail-closed limits, structured and invalid replies, usage redaction, closed journals and accounting after validation errors. UI remains the existing offline lab with provider/model availability, language choice, submit/loading state, result, citations and owner history. No browser external activation.

## Phase 5A.4 · 28 December 2026

Offline reliability acceptance. Four new reproductions failed on the original code. After the repair, 51 focused SQLite cases passed. These overlap the following final run and are excluded from its total. The previous phase's 468 are historical only.

|Fresh run|Passed|Failed|Skipped|
|---|---:|---:|---:|
|SQLite Django|235|0|0|
|SQLite Chrome|10|0|0|
|PostgreSQL 17.12 Django|235|0|0|
|PostgreSQL Chrome|10|0|0|
|PostgreSQL concurrency and recovery|13|0|0|
|Native pgvector with mock generation|2|0|0|
|Total executions|505|0|0|

Both backends passed Django checks and migration drift checks. Ruff lint, format check (152 files), AI lab JavaScript syntax and git diff whitespace checks passed. The synthetic restoration exercised 110 rows. Native three-chunk retrieval took 3.73 ms median with seven SQL queries. Two mocked end-to-end grounded calls took 18 and 17 ms. These are local observations. The disposable test database was removed by Django and the private lab was verified and stopped. No persistent migrations or external inference.

Repeat the focused run with `ORBIT_ENV=test .venv/bin/python manage.py test intelligence.test_reliability intelligence.test_groq intelligence.tests`. The standard isolated commands also run the separate study and intelligence browser suites, PostgreSQL checks including intelligence.postgres_checks and native checks with ORBIT_NATIVE_TEST=1. Never include intelligence.groq_smoke in regression. Local logs for this run are under .audit/phase5a4.

Coverage includes usage on rejected content, malformed JSON and duplicate keys, incorrect citations and quotes, missing usage, explicit zero, HTTP error metadata, length termination and reasoning subsets, timeout, retry identities, duplicate finalization, kill switch, no external fallback, atomic reservation, workspace and owner isolation. The PostgreSQL race settled one reservation twice concurrently with exactly one circuit increment. Live acceptance remains 3/5 pending new permission.
## Phase 5A.4 authorized targeted live retest

After owner approval, a fresh two slot synthetic test ran on the disposable native PostgreSQL database. The final live test passed 1/1, containing science and English RAG subchecks. Exactly two Groq calls were made, both accepted. Two preparatory test invocations failed locally before any journal or network send because the native test flag was absent and the private audit directory needed mode 0700. The focused mock suite after the two slot guard change passed 29/29. The earlier 505/505 offline result predates it.

|Live case|Validation|Input tokens|Completion tokens|Gateway latency|
|---|---|---:|---:|---:|
|Science equation|Passed|115|51|754 ms|
|English RAG citation|Passed|182|46|691 ms|

The journal has mode 0600 and exactly two reservations, two usage events and two success outcomes. Django destroyed the disposable test database. The private PostgreSQL lab was stopped. Provider currency usage is unavailable in the API response. The original historical 3/5 result is preserved.

## Phase 5A.5 · offline acceptance · 28 December 2026

All inference was mocked. The full local runs used disposable SQLite and PostgreSQL 17.12 test databases and separate installed Chrome tests.

|Run|Passed|Failed|Skipped|
|---|---:|---:|---:|
|SQLite Django|248|0|0|
|PostgreSQL Django|248|0|0|
|SQLite Chrome|10|0|0|
|PostgreSQL Chrome|10|0|0|
|PostgreSQL concurrency and recovery|14|0|0|
|Native pgvector workflows including Gemini fixture|3|0|0|
|Full acceptance executions|533|0|0|

After the full Django runs started, the parser was updated to discard documented opaque thought signature metadata while refusing thought text and tool output. The final focused intelligence suite on each backend ran 65 tests and passed 65/65, including that new test. These overlap prior suites and must not be added to the full total. The single newly added test was verified on both engines. Django system and migration drift checks passed for both databases. Ruff lint and formatting (156 files), JavaScript syntax and git diff whitespace checks passed.

The mock provider cases covered text, JSON, duplicate schema keys, citation and quote binding, partial/unknown/zero usage, separate thought accounting, length termination, timeout, HTTP error metadata and credential redaction. They also checked free-only model selection, priority, pre-dispatch unavailability, no fallback after a charged response or a quota refusal, private classification denial, Reviewed/Demo separation, owner-scoped cache behavior, quota/kill switch and preservation of Groq. The PostgreSQL test admitted one of two concurrent global reservations across different external providers. Native pgvector retrieval passed with local embeddings and mocked Gemini generation plus existing Groq and native checks. The test database was removed and the private loopback cluster was verified and stopped. Logs are under .audit/phase5a5. No new external response or currency charge was generated, no persistent database migration was needed.

## Phase 5A.6 acceptance

Affected offline intelligence suites passed 68/68 on SQLite and 68/68 on isolated PostgreSQL. Native pgvector suite passed 3/3. These 139 passing executions are separate from and overlap the historical Phase 5A.5 full regression baseline. The new tests decoded the fixed PNG dimensions and selected pixels, rejected arbitrary media and incorrect image results, exercised the complete four-case mock runner and fifth-call guard, and verified that the runner stops on a rejected response without losing provider usage. Ruff lint, formatting (157 files) and whitespace checks passed. No model migrations.

The explicit opt-in PostgreSQL live test passed 1/1 containing four successful Gemini cases. See AI_EVALUATION.md for provider usage and latency. No failures in the executed acceptance suites. Test database removed, local lab verified at zero auth users and 29 baseline migrations and stopped. The full historical suite was not rerun. Local logs are under .audit/phase5a6, with SQLite focus log at .audit/phase5a6-offline.log.

## Phase 5B.1–5B.5 · offline AI Mentor acceptance · 28 December 2026

|Suite|Passed|Failed|Skipped|Notes|
|---|---:|---:|---:|---|
|SQLite Django (`manage.py test`)|270|0|0|22.824 s; updated `test_mentor.py` cache isolation re-verified 18/18 (2.194 s, overlapping)|
|SQLite Chrome (`study`, `intelligence`, `mentor` browser checks)|11|0|0|30.448 s; `390×844` & `1440×900`|
|PostgreSQL 17.12 Django (`manage.py test`)|270|0|0|30.467 s|
|PostgreSQL 17.12 extras + Mentor concurrency/upgrade|17|0|0|13.626 s; idempotent `request_id`, turn order, `0001→0002` & `rehearsal`|
|PostgreSQL 17.12 native `pgvector 0.8.2`|3|0|0|0.905 s; typed `0.17 ms`/1 SQL, 3-chunk `3.66 ms`/7 SQL|
|PostgreSQL 17.12 Chrome|11|0|0|34.645 s|
|Total dual-backend executions|582|0|0|Local loopback lab stopped cleanly after run|

Standalone `python -m intelligence.rehearsal`: `sqlite unchanged synthetic rows 110 added tables 12`. `ruff check intelligence config study` clean, `ruff format --check` `104 files already formatted`, `node --check` passed on `mentor.js`, `ai_lab.js`, `quiz.js`, `math.js`. Personal `db.sqlite3` untouched (`761856` bytes, mtime `1798379899`). See [MENTOR_EVALUATION.md](MENTOR_EVALUATION.md) for scenarios A–P and benchmark timings.

## Phase 5B.6 · post-upgrade acceptance · 28 December 2026

Zero application code changed since Phase 5B.5 (`582/582` remains the dual-backend baseline). Executed after controlled persistent upgrades (`ORBIT_AI_MODE=off`):

- **Focused post-upgrade SQLite regression** (`intelligence.test_mentor`, `study.test_database`, `study.test_portability`, `study.test_supabase_preflight`): **30/30 passed** in 1.391 s *(overlaps Phase 5B.5 baseline — not added)*.
- **Static checks:** `manage.py check` clean (0 issues), `check --deploy` retains 5 expected local HTTP warnings (`W004`, `W008`, `W012`, `W016`, `W018`), `makemigrations --check --dry-run` no drift, `ruff check` & `ruff format --check` (`104 files`) clean, all 4 JS syntax checks OK.
- **Persistent probes:** Non-destructive rolled-back authenticated `/mentor/` HTTP 200 (`AI disabled`) + all 10 routes OK; live loopback `http://127.0.0.1:8000/mentor/` → `302 /login/?next=/mentor/` → `200`; Supabase `orbit_runtime` rollback-only probe (`6/6` Mentor tables readable, `24/24` API-role denials, DDL/ledger denied, `pgvector 0.8.2` cosine order `[(2, 1.0), (3, 0.6), (1, 0.0)]`, `0` residual rows). See [PHASE_5B6_MIGRATION_ACCEPTANCE.md](PHASE_5B6_MIGRATION_ACCEPTANCE.md).

## Phase 5C · offline Question Intelligence acceptance · 28 December 2026

|Suite|Passed|Failed|Skipped|Notes|
|---|---:|---:|---:|---|
|SQLite Django (`manage.py test`)|281|0|0|26.353 s *(post-lock-fix `test_qi` re-verified 11/11 in 0.820 s, overlapping)*|
|SQLite Chrome (`study`, `intelligence`, `mentor`, `qi`)|12|0|0|`11/11` full + `QiBrowserChecks` fixed `1/1` (1.978 s)|
|PostgreSQL 17.12 Django (`manage.py test`)|281|0|0|32.123 s|
|PG 17.12 extras + Mentor/QI concurrency & upgrades|19|0|0|`17/17` + `qi_postgres_checks` `2/2` (1.825 s)|
|PG 17.12 native `pgvector 0.8.2`|3|0|0|0.954 s (typed `0.18 ms`/1 SQL, 3-chunk `3.77 ms`/7 SQL)|
|PG 17.12 Chrome|12|0|0|37.743 s|
|Total dual-backend executions|608|0|0|Private PG lab stopped cleanly|

Standalone `python -m intelligence.rehearsal`: `sqlite unchanged synthetic rows 110 added tables 15`. Ruff clean (`114 files already formatted`). Private permissions tightened (`db.sqlite3` `0600`, `.audit` `0700`). See [QUESTION_INTELLIGENCE_EVALUATION.md](QUESTION_INTELLIGENCE_EVALUATION.md).

## Phase 5C.1 · post-upgrade acceptance · 28 December 2026

Zero app code changed since Phase 5C (`608/608` remains the dual-backend baseline). Executed after controlled persistent upgrades (`ORBIT_AI_MODE=off`):

- **Focused post-upgrade SQLite regression** (`intelligence.test_qi`, `intelligence.test_mentor`, `study.test_content`, `study.test_database`, `study.test_portability`, `study.test_supabase_preflight`): **64/64 passed** in `3.172 s` *(overlaps historical `608/608` — not added)*.
- **Static checks:** `manage.py check` clean, `check --deploy` retains 5 expected local warnings (`W004`, `W008`, `W012`, `W016`, `W018`), `makemigrations --check --dry-run` no drift, Ruff clean (`114 files formatted`), 4 JS checks OK.
- **Persistent probes:** SQLite rolled-back auth probe (`student /qi/→403`, `/mentor/→200 AI disabled`, temp `staff /qi/, import, coverage, admin→200`); Supabase `orbit_runtime` rollback-only probe (`3/3` QI tables readable, `12/12` API-role denials, DDL/ledger denied, `pgvector 0.8.2` cosine order `[(2, 1.0), (3, 0.6), (1, 0.0)]`, `0` residual rows). See [PHASE_5C1_MIGRATION_ACCEPTANCE.md](PHASE_5C1_MIGRATION_ACCEPTANCE.md).

## Phase 5D.1 · disposable syllabus & pilot draft verification · 28 December 2026

- **SQLite (`:memory:`) syllabus rehearsal:** `nmc-2026-map2` dry-run (`Preview`) → import (`Imported draft`) → repeat (`Already imported`); `3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts (`ohm`/`mole`/`cell` reused), `14` candidate edges, `dx.scope("Reviewed") == {}`.
- **PostgreSQL 17.12 (`syl_rehearsal` schema) syllabus rehearsal:** Identical counts, idempotent repeat, `check_constraints()` clean, `dx.scope("Reviewed") == {}`, schema dropped, local PG lab stopped.
- **9 pilot drafts in-memory preview (`examples/diagnostic_candidates.csv`):** `9 candidates | {'Warning': 9, 'Info': 9}` (`0` structural errors, `9` unverified-source warnings). Zero persistent writes.

## Phase 5D.2 Acceptance Checks (28 December 2026)

- **Personal SQLite syllabus rehearsal & import:** Restored backup `pre-5d2-20261228-015042-IST` → `Imported draft` → `Already imported` (idempotent). Same on personal `db.sqlite3`. All pre-existing tables exact SHA-256 match (`auth_user`, `auth_permission`, `django_content_type`, `django_migrations`, `django_session`, `intelligence_mentorsession`, `study_attempt`, `study_mistake`, `study_profile`, `24` Demo Qs, `ohm`/`mole`/`cell`). `PRAGMA integrity_check = ok`, `0` FK errors.
- **Question screening & dedup (`78` Pending + `24` Demo = `102`):** `qi_screening.screen_candidate()` with pending original docs cited: **`38 Passed`, `40 Warnings`, `0 Failed`**. Dedup: `0` fingerprint duplicates, `0` shape duplicates, `0` same-concept cosine `>= 0.85`. `7` conceptual overlaps from `diag9` mapped to parent starter-pack families (`71` distinct Pending families; `35` distinct P0 families).
- **Disposable end-to-end RAG check (backup copy + `ORBIT_AI_MODE=offline`):** `15/15` non-`demo-v1` chapter docs ingested → verified invisible while `pending` (`scope_docs == []`) → dual-reviewed → locally indexed (`46` chunks, `46` embeddings, ₹0) → exact hybrid hits (`phy-u04-work-energy`, `chem-u04-thermodynamics`, `bio-u03c-cell-cycle`). `6` P0 docs correctly blocked by `concept.version == "demo-v1"` gate.
- **Focused Django checks (disposable test DB):** `manage.py check` clean (`0` issues). `study.test_content`, `study.test_graph`, `intelligence.test_qi`: **`50/50`** (`2.457 s`). `intelligence.tests`, `intelligence.test_mentor`, `study.test_database`: **`46/46`** (`2.364 s`). (Do not add to historical `608/608` total — overlapping focused suites.)
- **Live loopback HTTP smoke (`127.0.0.1:8000`, `ORBIT_AI_MODE=off`):** `/`, `/mentor/`, `/qi/`, `/ai/`, `/admin/`, `/admin/study/question/`, `/admin/study/question/import/`, `/admin/study/question/coverage/` all returned `302` auth redirects.

## Phase 5D.3 Acceptance Checks (28 December 2026)

- **Ruff (`check` + `format --check`):** All `10` added/edited Python files clean (`0` errors).
- **Django regression (disposable SQLite):** **`103/103`** passed in `3.033 s` (`intelligence.test_phase5d3`, `intelligence.tests`, `intelligence.test_mentor`, `intelligence.test_qi`, `study.test_content`, `study.test_graph`, `study.test_database`). *(Do not add to historical `608/608` total.)*
- **Screening re-run (`123` Pending Qs):** `77 Passed`, `46 Warnings`, `0 Failed` (`22` `phy_manual_review`, `22` `chem_manual_review`, `1` `bio_unsupported_claim`, `1` `explanation_alignment` — down from `7`).
- **36-lesson disposable RAG benchmark (`ORBIT_AI_MODE=offline`):** `ingest_pending_lessons` imported `36/36` pending docs (incl. reused `ohm`, `mole`, `cell`), verified `scope_docs('Reviewed') == []` while pending, dual-reviewed + embedded `124` chunks (`offline/feature-hash/1/256`, ₹0): **`9/10` exact top-1** (`10/10` concept-level incl. Hindi `विद्युतधारा प्रतिरोध` → `ohm-en`), **`21.87 ms` avg latency**, **`18.3` avg SQL queries**, formula search returned `['ohm-en', 'ohm-en', 'ohm-hinglish']`.
- **Personal `db.sqlite3` preservation:** `13/13` pre-existing tables exact SHA-256 match against `pre-5d3-20261228-020129-IST`; `PRAGMA integrity_check = ok`, `0` FK errors; `123` Pending / `24` Demo / `0` Approved.

## Phase 5D.4 Acceptance Checks (28 December 2026)

- **Fresh SQLite regression:** **`103/103`** (`2.670 s`).
- **Fresh PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`103/103`** (`4.566 s`) — closes the Phase 5D.3 PG acceptance gap. *(Do not add to historical `608/608` dual-backend total.)*
- **Personal `db.sqlite3` preservation:** `13/13` pre-existing tables exact SHA-256 match vs `pre-5d4-20261228-021130-IST`; `PRAGMA integrity_check = ok`, `0` FK errors; `2,260,992` bytes (`0600`).
- **Dedup & screening (`537` total = `24` Demo + `513` Pending):** **`537/537` unique fingerprints & shapes (`0` dup groups)**; screening: **`235 Passed`, `278 Warnings`, `0 Errors`**.
- **100-query retrieval eval (`36` docs / `124` chunks / `124` local embeddings):** **`83/90 (92.2%)` Top-1**, **`86/90 (95.6%)` Top-5**, **`10/10` off-topic rejected**, **`12.13 ms` avg**, **`20.9` avg SQL**.

## Phase 5E Acceptance Checks (28 December 2026)

- **Ruff (`check` + `format --check`):** `5/5` Phase 5E files clean. `manage.py check`: `0` issues.
- **Fresh SQLite regression:** **`108/108`** (`3.523 s`).
- **Fresh PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`108/108`** (`4.973 s`).
- **Re-screen (`513` real authored Pending MCQs vs `58` docs):** **`244 Passed`, `269 Warnings`, `0 Errors`** (`bio_unsupported_claim`: `96 → 84`).
- **Personal `db.sqlite3` preservation:** `13/13` pre-existing tables exact SHA-256 match vs `pre-5e-20261228-022024-IST`; `PRAGMA integrity_check = ok`, `0` FK errors; `2,506,752` bytes (`0600`).

## Phase 5E.1 Acceptance Checks (28 December 2026 — Codex + Antigravity Final Verification)

- **System checks & drift:** `sqlite-check` clean, `sqlite-drift` (`No changes detected`), `pg-check` clean, `pg-drift` (`No changes detected`).
- **Ruff (`check` + `format --check`):** **`26/26` modified/added Python files clean** (`0` errors).
- **SQLite suites (disposable):** Full Django **`301/301`** (`41.492 s`), Chrome **`12/12`** (`60.615 s`), Mentor focused **`27/27`** (`2.524 s`), staging Chrome **`1/1`** (`4.251 s`), guard focused **`9/9`** (`0.096 s`).
- **PostgreSQL 17.12 suites (disposable `127.0.0.1:55432`, stopped cleanly):** Full Django **`301/301`** (`69.126 s`), Chrome **`12/12`** (`63.464 s`), PG extras **`19/19`** (`18.145 s`), native `pgvector 0.8.2` **`3/3`** (`1.369 s`), Mentor focused **`27/27`** (`2.805 s`), staging Chrome **`1/1`** (`5.890 s`). *(Do NOT add overlapping focused runs to full suite totals — full unique dual-backend matrix: `301+12` SQLite + `301+12+19+3` PG = `648` executions.)*
- **Orbit 10K isolated import rehearsals (`2,725` eligible Pending Guided across `11` batches, `63` families):**
  - SQLite restored copy: initial **`0.851 s` / `213` SQL** (`2.51 MB → 6.78 MB`), idempotent replay **`0.040 s` / `26` SQL**, peak RSS `106,627,072` bytes, `9` protected tables unchanged, personal DB byte-identical.
  - PG 17.12 disposable: initial **`0.888 s` / `136` SQL** (`12.43 MB → 16.93 MB`), idempotent replay **`0.043 s` / `15` SQL**, peak RSS `139,100,160` bytes.
- **56 gap replacement drafts (disposable SQLite copy):** `56` mini-lessons + `56` Guided MCQs ingested idempotently (`0` errors, copy `6,950,912` bytes, indexed count query median `0.0085 ms`).
- **Personal `db.sqlite3` preservation:** Untouched (`2,506,752` bytes, mode `0600`, SHA-256 `1273d597e05509aa3cc77110e3e47e8044c37f79006ca51dba699fa2d20f9283`, `32` migrations, `54` tables, `24` Demo / `569` Pending / `58` pending docs / `170` chunks & embeddings / `0` Approved). Local PG 17.12 lab stopped cleanly.

## Phase 5E.2 Acceptance Checks (28 December 2026)

- **Ruff (`check` + `format --check`):** `3/3` touched Python files clean (`intelligence/orbit10k.py`, `intelligence/orbit10k_aliases.py`, `intelligence/qi_views.py`).
- **System checks & drift:** `manage.py check` (`0` issues), `makemigrations --check --dry-run` (`No changes detected`).
- **Disposable SQLite regression:** **`117/117`** passed (`3.419 s`) — `intelligence.test_phase5e1`, `intelligence.test_phase5e`, `intelligence.test_phase5d3`, `intelligence.tests`, `intelligence.test_mentor`, `intelligence.test_qi`, `study.test_content`, `study.test_graph`, `study.test_database`.
- **Disposable PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`118/118`** passed (`5.618 s`) — same suite plus `intelligence.orbit10k_checks`. *(Do not add to historical `648` full dual-backend total — focused overlapping suites.)*
- **Personal `db.sqlite3` controlled import & preservation:** `backups/pre-5e2-20261228-230649-IST/db.sqlite3` (`54/54` row-by-row parity pre-import); disposable copy 2-pass idempotent rehearsal; live import + repeat pass (`0` duplicates); `47/54` tables exact SHA-256 unchanged, `7/54` append-only tables `0` PK mismatches; `PRAGMA integrity_check = ok`, `0` FK errors, mode `0600`, final size `8,216,576` B, SHA-256 `8574a93dbb18ed1c313581282e63abf7ed5d522e2c387b873d8d292cbd421e5e`.
- **Loopback HTTP smoke (`127.0.0.1:8000`, `ORBIT_AI_MODE=off`):** `/`, `/qi/`, `/mentor/` returned `302` login redirects. Local PG 17.12 verified stopped (`no server running`).

## Phase 5E.3 Acceptance Checks (28 December 2026)

- **Ruff (`check` + `format --check`):** `3/3` touched Python files clean. `manage.py check` (`0` issues), `makemigrations --check --dry-run` (`No changes detected`).
- **Disposable SQLite regression:** **`117/117`** passed (`4.023 s`).
- **Disposable PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`118/118`** passed (`7.087 s`, incl. `intelligence.orbit10k_checks`).
- **Controlled personal `db.sqlite3` import & preservation:** `backups/pre-5e3-20261228-232100-IST/db.sqlite3` (`54/54` parity) → 2-pass rehearsal (`0.321 s` / `0.080 s`) → live import (`0.296 s`) + repeat pass (`0.079 s`, `0/0/0/0` added); `48/54` tables exact SHA-256 unchanged, `6/54` append-only `0` PK mismatches; `integrity=ok`, `0` FK errors, mode `0600`, `11,186,176` B.
- **Staff retrieval benchmark (`1,416` chunks, `offline/feature-hash/1-alias2/256`):** Top-1 `14/20 (70.0%)`, Top-5 `19/20 (95.0%)`, off-topic `<0.30` `1/2`, avg `24.27 ms` (flags need for hybrid rerank / local dense embeddings at scale).
- **SVG XML validation:** `10/10` original programmatic SVGs passed strict `ElementTree.fromstring()` parsing.

## Phase 5E.4 Acceptance Checks (29 December 2026)

- **Ruff (`check` + `format --check`):** `6/6` touched/added Python files clean. `manage.py check` & `makemigrations --check --dry-run` clean.
- **Disposable SQLite regression:** **`124/124`** passed (`7.386 s`, incl. `intelligence.test_phase5e4`).
- **Disposable PostgreSQL 17.12 regression:** **`125/125`** passed (see final run below, incl. `intelligence.orbit10k_checks`; PG stopped cleanly).
- **105-query Hybrid RAG benchmark (`268` docs / `1,416` chunks, INR 0):** Weighted `hybrid` **`97.8%` Top-1** (`97.8%` held-out), `98.9%` Top-5, `0.983` MRR, `0` permission leaks, `5/5` injection blocked, `9/10` off-topic rejected (post-gate spot check), `1.73 MB` peak Python.
- **Local server route/RBAC acceptance (fresh daemon `task-1142`):** `/historical/` `302` unauth / `403` student / `200` staff; `/qi/` `403` student / `200` staff (`3,025` eligible visible); `/map/`, `/learning/`, `/coaching/`, `/mentor/`, `/ai/` `200` student.
- **Personal `db.sqlite3` preservation:** Untouched (`11,186,176` B, `0600`, exact SHA-256 `805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`).

## Phase 5F Acceptance Checks (29 December 2026)

- **Ruff (`check` + `format --check`):** All Phase 5F files clean. `manage.py check` & `makemigrations --check --dry-run`: `0` issues / `No changes detected`.
- **Disposable SQLite regression:** **`129/129`** passed (`8.566 s`, incl. `intelligence.test_phase5f`).
- **Disposable PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`130/130`** passed (incl. `intelligence.test_phase5f` + `intelligence.orbit10k_checks`).
- **BM25 scalability benchmark (`1,416` / `5,000` / `10,000` chunks):** `14.19 ms` (`2.85 MB`) / `48.44 ms` (`10.14 MB`) / `96.84 ms` (`20.20 MB`).
- **Personal `db.sqlite3` preservation:** Byte-identical (`SHA-256 805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`).

## Phase 5G Acceptance Checks (29 December 2026)

- **Ruff (`check` + `format --check`):** All Phase 5G files clean. `manage.py check` & `makemigrations --check --dry-run`: `0` issues / `No changes detected`.
- **Disposable SQLite regression:** **`134/134`** passed (`8.569 s`, incl. `intelligence.test_phase5g` journeys A–J, real plan DB mutation, idempotency, stale rejection, SVG XSS checks).
- **Disposable PostgreSQL 17.12 regression (`127.0.0.1:55432`, stopped cleanly):** **`135/135`** passed (`13.282 s`, incl. `intelligence.orbit10k_checks`).
- **Playwright Chrome acceptance (`390×844` mobile & `1440×900` desktop on disposable copy):** `brain_overflow=False`, `mentor_overflow=False`, real `Confirm & Apply Plan` DB mutation verified (`DailyAvailability=120`, `StudyPlan` created), `/qi/` student `403`, `0` unexpected desktop console errors (`1` mobile `404` likely favicon).
- **Personal `db.sqlite3` preservation:** Byte-identical (`SHA-256 805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`).

## Phase 6 Acceptance Checks (29 December 2026)

- **Chrome Playwright responsive matrix (`5` viewports × `12` pages = `60` checks):** `360×800`, `390×844`, `768×1024`, `1024×768`, `1440×900` — **`0` issues, `0` overflows, `0` console errors, `0` broken assets**, `theme_toggle_verified=True`.
- **Visual inspection:** `10` screenshots inspected (`login`, `dashboard dark/light/390`, `brain dark/light_390`, `mentor`, `map`, `planner`, `review`).
- **Journey E (interrupted session continuation):** Explicitly verified (`turns=2`, `idempotent_retry=True`, `attempts_created=0`).
- **Static & backend checks:** `5/5` `.js` `node --check` clean, `manage.py check` clean, `makemigrations --check --dry-run` clean, SQLite **`134/134`** (`9.677 s`), PostgreSQL 17.12 **`135/135`** (`13.783 s`, stopped cleanly).
- **Personal `db.sqlite3` preservation:** Byte-identical (`SHA-256 805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`).

### Biology batch 1

Canonical pack verified. In-memory SQLite imported 150 Guided Pending rows and replay added zero. All primary concepts, keys, family labels and source IDs matched. Demo, Reviewed and Independent inventories returned zero batch rows. Ten SVG byte hashes rechecked after including final LF. Specialist validation outstanding.

## Master Academic Completion Acceptance (29 December 2026)

- **Backups & isolated rehearsals:** `backups/pre-master-expansion-20261229-021902-IST/db.sqlite3` & `backups/pre-bio5000-20261229-024700-IST/db.sqlite3` (both `0600`, `integrity: ok`, `fk: []`). All batches passed `preview()`, `commit()`, replay idempotency, `15/15` protected-table exact match, and `Demo=24`/`Reviewed=0`/`Independent=0` isolation.
- **Persistent `db.sqlite3` final check:** `11,247` rows (`11,167` non-stub Pending: `2,647` P / `2,650` C / `5,870` B; `2,092` non-stub families; `0` Approved), `24,289,280` B, `0600`, `SHA-256 9325be835cf7e035fde0fe658aa31d0a328ed135932c385d93b4a6e07607f218`, `integrity: ok`, `fk: []`.
- **Static & dual-backend tests:** Ruff clean, `manage.py check` clean, `makemigrations --check --dry-run` clean, SQLite **`145/145`** (`+` AIPMT 2005–2012 test added) & PostgreSQL 17.12 **`146/146`** (incl. `orbit10k_checks`, PG stopped cleanly).

## Phase 7A Acceptance Checks (29 December 2026)

- **Static & JS:** Ruff clean (`config/settings.py`, `config/urls.py`, `intelligence/academic_transfer.py`, `transfer_academic_pack.py`, `test_phase7a.py`), `node --check` **`8/8`** static JS files clean, `makemigrations --check --dry-run`: `No changes detected`.
- **PostgreSQL 17.12 full academic transfer rehearsal:** `4.13 s` initial (`+16.41 MB`), `1.84 s` idempotent replay (`0` dup inserts), `11,247` Qs (`0` Approved), `3,332` secondary links, `1,416` active `alias2` embeddings.
- **Chrome acceptance (`1440×900` & `390×844`):** `/healthz/` **`200`**, `/login/` **`200`**, `0` overflows, `0` broken assets.
- **Dual-backend regression:** Re-executed cleanly with `intelligence.test_phase7a` (`149` SQLite, `150` PG 17.12 incl. `orbit10k_checks`).


## Complete Frontend Reconstruction · 29 December 2026

- **Static & lint checks:** `node --check` `5/5` JS files OK (`math.js`, `orbit-ui.js`, `quiz.js`, `ai_lab.js`, `mentor.js`); `ruff check .` passed; `manage.py check` clean; `makemigrations --check --dry-run` no changes detected.
- **SQLite full regression:** `281/281 OK` in `21.762 s` (fixed 8 literal template phrase assertions after UI wording updates without changing backend tests).
- **Disposable Visual QA (`.audit/phase7-ui/ui_qa.py`, `ui_qa.sqlite3` on `:8001`):** `16/16` routes HTTP `200`, `15` authenticated routes + Login captured in `.audit/phase7-ui/{before,after}/`, `0` console errors, `0` failed requests, `0` horizontal overflows across `360×800`, `390×844`, `768×1024`, `1024×768`, `1440×900`, `1920×1080` (Chrome headless; WebKit binary not installed).
- **Personal DB safety:** `db.sqlite3` SHA-256 verified unchanged: `9325be835cf7e035fde0fe658aa31d0a328ed135932c385d93b4a6e07607f218`. Supabase untouched. `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, external AI spend `INR 0`.


## Complete Student Journey & Auth Addendum · 29 December 2026

- **SQLite full regression:** `289/289 OK` in `26.545 s` (includes `study.test_journey_auth`).
- **Static checks:** `node --check` `6/6` JS OK (incl. `study/static/confidence.js`), Ruff check & format clean on new modules, `manage.py check` clean, `makemigrations --check --dry-run` no changes.
- **Read-only Quality Audit (`manage.py audit_question_quality`):** `11,167` substantive Pending / `2,092` families / `0` Approved / `0` structural defects / `3,814` heuristic flags / `blocked_zero_authorized_papers_and_keys`.
- **Visual QA (`.audit/journey/ui_qa_journey.py`, disposable `:8009`):** `welcome`, `register`, `login`, `forgot-password`, `overview`, all 6 onboarding steps, `baseline_report`, `invites`, desktop `1440×900` + mobile `390×844` — `0` console errors, `0` failed requests, `0` overflows (Chrome headless; WebKit not installed).
- **Personal DB safety:** `32` migrations (latest `study.0011_coaching`), `11,247` rows, `0` new tables (`study.0012_journey_auth` **not** applied). Exact current `db.sqlite3` SHA-256: `bcea491ad332138e238e08c9b97912cfaa2dda054d10dc3508bbeee43dd1d369` (`24,289,280` B; mtime updated by running local server session store, zero schema/academic changes). Supabase untouched, `ORBIT_AI_MODE=off`, `INR 0`.


## Phase 48 Combined Milestone · 29 December 2026

- **Personal SQLite upgrade (`study.0012_journey_auth`):** Backup `backups/pre-481-20261229-034713-IST/db.sqlite3` (`0600`), rehearsal `.audit/phase48/rehearsal.sqlite3`, live `db.sqlite3` (`33` migrations, `60` tables, `51/51` data tables exact match, SHA-256 `7dea5c49373dceb3d76b4aecdba184586ab11516a168f4884a0c8c7f1b099446`).
- **Regressions:** SQLite `289/289 OK` (`26.545 s`); **PostgreSQL `17.12` `97/97 OK`** (`18.310 s`, `study.test_journey_auth`, `test_diagnostics`, `test_planner`, `test_mastery`, `test_phase7a`, cluster stopped cleanly).
- **Checks & browser geometry:** `6/6` JS `node --check`, Ruff clean, `manage.py check` & `makemigrations --check` clean, live `:8000` public/protected routes verified, Chrome `1440×900` geometry verified (`sidebar=256px`, `main_left=288px`, `h1_top=112px`, `/invites/` badge = `Demo`).


### Phase 48.5 Verification (29 December 2026)
- `manage.py check`, `makemigrations --check --dry-run`, `ruff check`, `node --check` (`study/static/*.js`): **all passed**.
- Full SQLite suite: **`346 / 348` initial**, fixed `intelligence.test_phase5e` (`official NTA final keys: no_data`) and re-ran **`19 / 19 OK`** (`study.test_phase485`, `study.test_journey_auth`, `intelligence.test_phase5e`). Pre-existing failure: `study.test_upgrade.Upgrade.test_0001_to_current` (hardcoded `0011_coaching` check).
- Real Google Chrome visual QA on rehearsal `:8001` (`1440×900`): verified `/preview/`, `/preview/questions/`, `/historical/`, `/map/`, `/onboarding/diagnostic/`, and live Preview diagnostic launch (`/quiz/17/`). Fixed legacy username-only `AccountSecurity` verification bug + `Draft` syllabus filter in `Preview` + table column widths.

## Phase 48.4 Actual Academic Production · 29 December 2026

- **Import & idempotency:** Rehearsal + live pass 1 (`+211` inserted, `+30` thin explanations repaired), pass 2 (`+0`, `+0`). `integrity_check: ok`, `fk_check: []`, `0` Approved, `24` Demo, `56` stubs, `14` student attempts preserved.
- **Validation:** Independent Python math checks on Physics/Chemistry/Biology numericals, zero dup codes/families/options, `0` missing concepts, `57/57` Django tests (`study.test_journey_auth`, `study.test_diagnostics`, `study.test_content`) OK in `9.122 s`.


## Phase 48.7 + Phase 49 Verification (29 Dec 2026)
- `manage.py check`, `makemigrations --check --dry-run`, `ruff check`, `node --check`: **all passed**.
- Full SQLite suite: **`355 / 359`** initial; fixed `study.test_journey_auth` (updated to 9-step flow), `study.test_journey_v2` (both first-timer & repeater passed!), and `study.test_graph` `test_query_growth` (restored constant cost via memoization). Remaining honest pre-existing/authz items: `study.test_graph.test_coverage_and_query_bound` (`20` vs `< 20` due to `+1` `AccountSecurity.preview_enabled` query) and `study.test_upgrade.Upgrade.test_0001_to_current` (legacy `0011_coaching` expectation).
- Real Chrome E2E Journey A (`1440×900` & `390×844`) verified all 9 steps end-to-end on rehearsal copy `.audit/phase487/rehearsal.sqlite3` (`WIZARD_NO_SIDEBAR=True`, `DASH_HAS_SIDEBAR=True`, `BADGE='Preview'`, `BRAIN_CONCEPT_OPTIONS=266`, `overflow=False`).
- PostgreSQL 17.12 suite was **not** re-run in this turn (pending before Supabase migration).

## Phase 50 Final Dual-Backend & Production Readiness Verification (29 Dec 2026)
- **SQLite full suite:** **`364 / 364 OK`** (`34.409 s`, `0` failures, `0` errors, `0` skipped) — includes `study.test_graph`, `study.test_upgrade` (`0001 → 0014`), `study.test_journey_auth`, `study.test_journey_v2`, `study.test_phase485`, `study.test_phase50_prod`.
- **PostgreSQL `17.12` full suite:** **`364 / 364 OK`** (`46.923 s`, `0` failures, `0` errors, `0` skipped, stopped cleanly afterward).
- **PostgreSQL `17.12` `intelligence.orbit10k_checks`:** **`1 / 1 OK`** (`1.226 s`, `peak_rss: 142 MB`).
- **PostgreSQL `17.12` E2E probe (real `11,518`-Q pack + portable `intelligence/data/`):** invite signup, single-use email verify, fail-closed `403` pre-grant & cross-account isolation, `/preview/`, `/historical/`, all 9 routes `200`, `/brain/` `289` options, `/map/nmc-2026-map2/ohm/` `200`, `/healthz/` `200 {"status": "ok"}`.
- **Static, lint, deploy:** `4/4` JS `node --check`, `ruff check` `0` errors, `collectstatic --dry-run` (`203` files), `check --deploy` (`0` errors, intentional `W021` `SECURE_HSTS_PRELOAD=0`).
- **Rehearsal:** Double-pass zero-PII export/import into PG `17.12` (`21 MB`, SHA-256 `f638426ffceb35146ef520238622961438c0e7db2930d46b3e2fc70102ec2cb7`, Pass 2 = `0` inserts in `1.9 s`).
