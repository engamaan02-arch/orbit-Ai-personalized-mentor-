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

## Phase 3B · 26 December 2026

Verified personal study 0005_content read-only and baseline 53 passing. Created 0006_knowledge_graph, versioned placements, dependencies, question prerequisite tags, import_syllabus and staff inventory, comparisons, Knowledge Map, evidence and investigation services. Updated models, admin, content and imports, URL configuration, templates and CSS. Added examples/syllabus, graph tests, migration and Chrome coverage, graph benchmark and [guides](KNOWLEDGE_GRAPH.md). Branding preserved.

Final 64 Django and four Chrome cases passed. Only disposable databases migrated. A provisional preview at 127.0.0.1:8001 used an ignored local database and separate accounts. The 2026 NMC document matched all 50 unit IDs and start pages. The 99 internal topic groups, 265 objectives and 14 candidate edges need review. No approved questions, official 2027 syllabus or verified graph are bundled.

Next checkpoint is Phase 3B.1. Reconcile detailed source entries and independently review priority placements, edges and permitted questions. Obtain explicit authorization before backing up, rehearsing and upgrading the personal database. Do not seed the personal workspace or start Phase 3C without direction.

## Phase 3B.1 · 26 December 2026

Stopped the personal server. Verified the SQLite API backup and independent restore, rehearsed only 0006_knowledge_graph, compared all preexisting rows and fields and upgraded the unchanged personal 0005 database with authorization. Integrity, foreign keys, migration history, canonical grades and demo isolation passed. No personal dataset import. Local personal server 8000 and isolated preview 8001 restarted.

Updated the 2026 example to map2. The preview retained map1 and explicitly reused all 265 identical concept IDs for map2. Added staff provenance, decision notes and dispute filtering in study/admin.py plus regression and mobile checks. Added ACADEMIC_VALIDATION.md, ACADEMIC_COVERAGE.csv, ACADEMIC_REVIEW_CHECKLIST.md, CONTENT_ACQUISITION_PLAN.md and examples/resource_review.csv. 66 Django and 4 Chrome tests passed. Academic validation remains open. Next work is qualified P0 review and rights-cleared content acquisition. No Phase 3C work.

## Phase 3C · 26 December 2026

Verified the Phase 3B.1 baseline and the installed personal schema read-only. The personal database remains on **0006_knowledge_graph** with 24 Demo rows, no syllabus versions and zero approved questions. **0007_diagnostics is pending**. Do not start current code against that file, migrate it or import any preview data without separate authorization and a successful backup, restore and rehearsal.

- Implemented optional preparation profile fields, immutable policy versions, a resumable three-stage session, selection log, active-time budgets, response controls, evidence summaries, bounded reviewed probes, independent confirmation, snapshots, correction invalidation and map overlays. Reused Attempt, queue, autosave, issue and regrading services. No runtime AI.
- Changed config/urls.py, study models, 0007, diagnostic services and views, admin, engine, regrade, map, templates, quiz.js, browser and migration tests. Added study/test_diagnostics.py, diagnostic_benchmark.py, four diagnostic guides, a candidate CSV and supporting handoff updates. README branding preserved.
- [Verification](TESTING.md) recorded 89 Django and six Chrome tests passing, zero failures, isolated migration preservation, clean system, drift, lint, format and JS checks. The largest selection sample was 2,996 candidate rows in 122.25 ms with nine queries. No unrelated benchmark reruns.
- [Engineering workflow](DIAGNOSTIC_ENGINE.md) is usable on disposable fixtures. An ignored preview on 127.0.0.1 port 8002 uses a migrated copy of the separate provisional graph preview. Use the existing local preview credentials in the ignored .env.graph-preview while that server is running. This preview is disposable. Neither its accounts nor its map were imported into personal data.
- Academic pilot blocked. Zero approved resources or questions, no reviewed map or required dependencies. Nine original AI candidate drafts passed isolated pending-import checks. They require rights evidence, independent solutions and specialist approval. Read [requirements](DIAGNOSTIC_CONTENT_REQUIREMENTS.md).
- Next checkpoint is separately authorized **Phase 3C.1** migration and acceptance, plus qualified academic review. Do not start Phase 3D, external AI or deployment automatically.

## Phase 3C.1 · 27 December 2026

Completed engineering acceptance. Added bounded server timing, pause and practice isolation, conflict handling and migration 0008. Authorized SQLite backup, independent restore, rehearsal and personal 0006 → 0007 → 0008 passed. All original values across 27 tables matched. Preview on 8002 uses its own upgraded file. No personal seed or import. See [acceptance](TESTING.md) and [reviewer packet](ACADEMIC_REVIEWER_PACKET.md). Zero approved questions. Specialist review, rights, placements and prerequisite validation remain open. Phase 3D awaits direction.

## Phase 3D · 27 December 2026

Verified the 3C.1 handoff, personal 0008 ledger read-only and 92 Django plus six Chrome baseline records. Implemented [mastery and retention](MASTERY_ENGINE.md), versioned policies, timestamps, delayed checks, revision priority, correction replay, learning history, student pages, map summaries and acquisition worksheets. Existing grading and delivery services remain in use. [Acceptance](TESTING.md) passed 115 Django and seven Chrome tests on isolated data. Synthetic 0008 backup, restore and 0009 rehearsal passed. An independent copy of the disposable graph preview runs on loopback port 8003 with 0009. Personal data remains on 0008. Do not launch this code against that file.

Next recommended milestone is 3D.1 controlled upgrade and acceptance with separate authorization. Academic delivery is blocked by zero approved questions, missing independent specialist review, resources, rights and reviewed mapping. No Phase 4A, runtime AI or public deployment.

## Phase 3D.1 · 27 December 2026

Authorized personal 0008 → 0009 upgrade passed. Stopped the personal server, verified SQLite API backup and independent restore, rehearsed only 0009, checked original equality and applied the same plan. Prior keys and values across 30 tables survived. Personal 8000 and separate Demo 8003 restarted. No imports or reseeding. Fixed unordered evidence replay, elapsed-time calculation across offset changes, premature interval growth and explicit revision exit. Isolated acceptance passed 120 Django and seven Chrome cases. See [tests](TESTING.md) and [planner inputs](PLANNER_INTEGRATION_CONTRACT.md). Engineering can proceed on isolated fixtures with direction. Academic review, rights, placements and inventory remain outstanding. Phase 4A has not started.

## Phase 4A recovery · 27 December 2026

Recovered 0010, policy and preference models, scheduling service, preview and task routes and templates. The interrupted baseline finished with 120 Django passes. System check and drift passed on isolated settings. Personal SQLite verified read-only at 0009. No planner tests yet. Fix the inventory name collision, stale input handling, carried work, prerequisite validity and schedule constraints next. Remaining work includes targeted scenarios, browser coverage, restored upgrade rehearsal, measurements, isolated preview and documentation.

### Planner service and workflow checkpoint

Fixed missing-inventory lookup and reused eligible guided inventory. Added graph validation, daily deferral expiry, balance and stability controls, dated overrides, policy and evidence change detection, protected activity and an override trail in pending 0010. Isolated check and migration drift passed. Planner acceptance unverified. Next run synthetic scheduling, preview, execution and regrade cases, then Chrome, rehearsal, measurements and docs.

### Synthetic workflow checkpoint

22 planner cases and the restored 0009 to 0010 migration rehearsal passed (23/23). The first run found repeated guided work displacing a retest, a malformed multiline fixture and a break expectation that ignored an existing commitment. Fixed and reran. Next verify responsive Chrome execution, provision the separate preview, benchmark and finish acceptance. Personal schema remains untouched.

### Planner acceptance checkpoint

27 planner cases and one restored migration case pass. Targeted Chrome passed at 390 and 1280 CSS pixels before final adjustments. Replanning carries consumed category budgets and break estimates. Added moved-time details, resource gaps and activity history. Existing demo preview copied into .audit/planner-preview.sqlite3 via SQLite backup. Reviewed and applied only 0010 to this copy. Integrity and foreign keys passed, all old rows across 28 study and auth tables matched plus 16 new permissions. Personal 0009 unchanged. Next run full regression, separate Chrome, final benchmark, static checks, preview route checks and complete the handoff docs.

### Phase 4A engineering acceptance · 27 December 2026

Recovered the interrupted implementation in place. Completed preferences, versioned policy, daily and rolling planning, capacity and prerequisites, dated exceptions, protection, backlog, signed acceptance, activity history, existing quiz integration and stale evidence checks. [Planner guide](ADAPTIVE_PLANNER.md) and [acceptance results](TESTING.md) cover scenarios A–M, regression and timings.

Final isolated acceptance passed 147 Django and eight Chrome cases, zero failures. Checks, migration drift, Ruff, JavaScript and restored-copy rehearsal passed. Five expected deployment warnings remain. Dedicated demo preview on 127.0.0.1 port 8004 uses 0010 and separate cookies. Personal SQLite verified read-only at 0009. No personal migration, import or reseed. No public deployment, runtime AI or Phase 4B work.

Next checkpoint is separately authorized Phase 4A.1. Read [deployment](DEPLOYMENT.md), verify the 0009 ledger, stop writers, create and verify a fresh backup, restore and rehearse only 0010 before any personal upgrade. [Known issues](KNOWN_ISSUES.md) include estimate limits and the separate academic block. Local approved questions and reviewed resource links remain zero.

## Phase 4A.1 · audit checkpoint

Verified 147 + 8 prior results, personal 0009 and only four additive models in pending 0010. Reproduced expired-window acceptance, redundant identical generations and missing protected-work conflict notice. Fixed all three. 31 isolated planner tests pass including failed retention producing one correction. Next run full checks, stop writers, verify backup and rehearsal before applying 0010.

### 4A.1 rehearsal checkpoint

151 Django and eight Chrome passed. Stopped 8000 and 8004 and verified no database handles. Private SQLite API backup backups/pre-4a1-20261227-025948-IST/db.sqlite3 and independent restore matched the personal 0009 original. Rehearsal of only 0010 preserved every existing field across 32 tables with integrity, foreign keys and expected additions verified. Next recompare original to backup and apply same guarded migration, verify routes and finish documentation.

### Phase 4A.1 final acceptance · 27 December 2026

Applied only 0010 after successful restore rehearsal and fresh original comparison. All earlier fields across 32 tables matched. Integrity and foreign keys passed. No migrations pending. Personal 8000 and demo 8004 restarted. Student route checks passed. Staff policy tested on fixtures only. 151 Django and eight Chrome passed with zero failures. See TESTING.md for A–J and deployment warnings. Personal inventory contains 24 Demo, zero approved or pending questions, zero reviewed links, placements or dependencies. Nine offline drafts still need specialist review. Engineering can proceed under separate direction using the new COACHING_INTEGRATION_CONTRACT.md. No Phase 4B implementation or external connection.

### Phase 4B checkpoint

Baseline 151 Django + 8 Chrome recorded. Added enrollment, activity and audit log models in additive 0011. No 4B tests yet. Next implement validated manual and JSON previews, then mapping, reporting, planner, UI, tests and isolated rehearsal. Personal remains 0010.

### Phase 4B checkpoint

0011 and manual/JSON validation, recurrence, preview, revision and import history implemented. No 4B run yet. Next add reporting and reviewed mappings in study/coaching.py, then integrate planner, dashboard and acceptance.

### Phase 4B checkpoint

Implemented progress, scores, mapping decisions, calendar union and flexible chunk projection into planner.build. System check passed. Next implement owner UI, staff review, tests and rehearsal before isolated release. No new regression results yet.

### Phase 4B checkpoint

Owner dashboard, course settings, manual editing, preview confirmation, progress reporting, mapping review, planner and history connected. Django check passed. Next extend study/test_upgrade.py through 0011, run focused scenarios and Chrome, benchmark and document. Personal remains 0010.

### Phase 4B checkpoint

13 focused coaching cases plus restored in-memory upgrade passed. Chrome CoachingBrowser passed at 390 CSS pixels. Permission revocation now exposes the live reason. Next exercise stale staff review, multiple courses and manual edits, benchmark, rehearse on a restored 0010 Demo copy and run full acceptance.

### Phase 4B checkpoint

18 coaching cases and restored upgrade passed. Added manual edit, stale staff revision, shared work, small capacity and full course-to-retention cycle. Rehearsed only 0011 on .audit/coaching-preview.sqlite3 restored from 0010 Demo, all 36 prior tables matched with expected metadata, integrity and FK OK. Next run final Django and Chrome suites, confirm benchmarks and launch isolated port 8005, then documentation. Personal 0010 unchanged.

### Phase 4B final isolated acceptance · 27 December 2026

Completed local coaching enrollment, bounded weekly import, progression and result reporting, reviewed mapping history, homework, catch-up work, planner integration, dashboard, admin and contracts. [Tests](TESTING.md) record A–M, 169 Django and nine Chrome passes, zero failures, benchmarks and restored-copy checks. Preview on localhost 8005 uses 0011. Personal database verified at 0010 without migration. No real provider or runtime AI, no public deployment or Phase 5A. Academic gates remain closed.

Next step is separate authorization for Phase 4B.1. Follow [deployment](DEPLOYMENT.md) starting with path and ledger checks, stopping writers, private backup, independent restoration and full rehearsal. Review [known limitations](KNOWN_ISSUES.md) and [coaching guide](COACHING_ENGINE.md).

### 4B.1 audit checkpoint

Reproduced and fixed case-variant enrollments, premature absence release, reassignment of scored test subjects and shared homework completion order. 21 isolated coaching tests plus restored upgrade passed. Personal 0010 verified and only 0011 pending. Next run full checks and stop writers before backup and rehearsal.

### 4B.1 rehearsal checkpoint

172 Django and nine Chrome passed. Servers 8000 and 8005 stopped. Private SQLite API backup backups/pre-4b1-20261227-032332-IST/db.sqlite3 and separate restore matched original. Only 0011 rehearsed. Prior fields across 36 tables matched. Expected additions, integrity and foreign keys passed. Next compare original again and apply the reviewed target, then check routes and document acceptance.

### 4B.1 personal upgrade checkpoint

Personal SQLite now on 0011 after an exact preflight match. All original rows and relationships across 36 prior tables preserved. Integrity, FK, additions and no pending migrations verified. Next verify student views, restart both servers and finish AI boundary and acceptance docs.

### 4B.1 final acceptance · 27 December 2026

Controlled personal upgrade to 0011 passed. Both local services running. 172 Django and nine Chrome passed. See TESTING.md for A–L and DEPLOYMENT.md for the private backup and restore checks. Zero approved questions, reviewed links, mappings, dependencies or verification inventory. AI_INTEGRATION_CONTRACT.md now documents current reads, trust and missing safeguards. Next engineering step under separate direction is offline synthetic Phase 5A work. Academic and provider use remain blocked.

### Phase 4C.0 · architecture audit complete

Roadmap change supersedes the previous next step. [4C foundation](SUPABASE_ARCHITECTURE.md) and [4C.1 security and migration acceptance](CLOUD_DATABASE_MIGRATION_PLAN.md) precede 5A. Read-only catalog shows 27 concrete study models, 39 non-internal tables and 11 study migrations through 0011_coaching. Reused the recorded 172 Django and nine Chrome passes. [Audit](POSTGRESQL_COMPATIBILITY_AUDIT.md) identifies backend settings, driver, SQLite-specific tooling and nullable regrade locking as immediate work. No PostgreSQL execution, hosted connection, personal transfer or new regression run. Academic gates remain closed. Next authorized implementation should start offline with portability fixes and synthetic PostgreSQL tests.

## Phase 4C offline · 27 December 2026

1. Audit recovered. Personal SQLite read-only ledger shows 11 study migrations through 0011_coaching. Recorded baseline 172 Django + 9 Chrome, no new results yet. Next implement explicit isolated settings, fix nullable regrade locks and exercise both engines before transfer, security and hosted instructions. No hosted access.

2. Explicit local, lab, test and verified-TLS hosted settings and optional Psycopg 3.3.11 wheel installed in .venv. SQLite benchmark entry points pinned. No tests yet. Next fix regrading, restore and owner serialization, then start a private test cluster. Docker daemon unavailable, extracted ARM64 test binaries under ignored .audit/pg4c.

3. Regrade locks attempts and related issues separately, course creation and planner acceptance/actions serialize on owner. PostgreSQL restore branch added. SQLite system check clean, suites pending. Next initialize loopback lab and run migrate, inspect constraints, then both suites.

4. Disposable PostgreSQL 17.12 on 127.0.0.1 port 55432, role orbit_lab with CREATEDB. Empty migration replay passed all 29 through study 0011. No vector extension in local catalog. Checks and drift clean on both, four settings tests passed. Next run manage.py test with ORBIT_ENV=test and each engine, then race, transfer and permission probes.

5. First cross-backend regression after settings and lock changes passed 176/176 separately on SQLite and PostgreSQL (zero failures/skips). Next run study.postgres_checks using separate connections, populated replay, synthetic parity and performance. Chrome and hosted hardening still pending.

6. Six PostgreSQL TransactionTestCase races passed, including duplicate submissions/evidence, acceptance and stale task lock, case variants, imports and progress, and correction replay. Local coverage only. Next exercise populated migration predecessors and synthetic cross-engine parity, measure PostgreSQL, then finish permission and Chrome checks.

7. Populated 0004→0007→0011 upgrade exercised backfill and parked attempts. Synthetic SQLite transfer passed 110 rows across 21 models, 27 sequences, hashes, authentication, constraints, partial indexes, next insert and exact field comparison. Next run PostgreSQL benchmark, security probes, both browser suites and final checks. No cloud or personal changes.

8. Reproduced fresh_family IntegrityError on simultaneous starts. Owner locking across starts, grading, diagnostic transitions, planner and coaching fixed it. Seven races plus upgrade and transfer passed. Added resolved-target runner guard and portable JSON/time/rollback tests. Local rollback-only roles allowed intended probe insert/select and denied four unauthorized operations. First Chrome run 9/9 each. Final suites in progress after hardening. Next collect .audit/pg4c/{sq,mg}final*.log, complete hosted setup and recovery docs, stop the private lab. Do not connect to Supabase.

9. Added PostgreSQL, security and Supabase setup guides. Existing orbit project remains owner-reported, unconnected. Final per engine 179 Django + 9 Chrome passed. PostgreSQL extras 9/9. No failures/skips. Next reconcile tracker, deployment, schema, verification records and known limits, stop only .audit/pg4c cluster and leave hosted authorization pending.

10. Phase 4C **offline acceptance passed**. See [verification](TESTING.md), [local setup](POSTGRESQL_SETUP.md), [security](DATABASE_SECURITY.md) and [manual checkpoint](SUPABASE_SETUP.md). Final 385 regression executions across two engines including repeated common tests, zero failures or skips. Separate benchmark passed. Checks, drift, Ruff, JS and dependency checks clean. Five local deployment warnings remain. Personal SQLite ledger rechecked read-only at 29 migrations through study 0011. Private lab stopped. No hosted connection, archive restore, real transfer, AI or academic approval. Next obtain explicit synthetic-only development authorization before the first read-only Supabase check, then address Phase 4C.1 grants, TLS, pooling and recovery gates.

## Phase 4C.1 · development acceptance in progress

Recovered the earlier 179 Django and nine Chrome passes per engine plus nine PostgreSQL extras directly from .audit/pg4c logs. Personal ledger checked read-only at 29 through 0011. Owner authorized synthetic-only development access and project-scoped provisioning. Git ignore verified before creating private mode-0600 .env.supabase-dev. Awaiting local bootstrap fields. Next rerun disposable acceptance and verify cloud identity read-only before any provisioning. Production and personal transfers excluded.

Local checkpoint. Verified the private cluster path, no pre-existing test DB, 29 migrations and no lab accounts. This run passed SQLite and PostgreSQL 183 Django + 9 Chrome each. PostgreSQL extras 10/10 after fixing loaddata cursor lifetime in the recovery test. Separate-schema logical restore matched 110 synthetic rows and the source. Local role probe allowed planned insert/read, denied four unauthorized operations and rolled back. No remote connection. Next validate private bootstrap via config.supabase_preflight after local entry and verify dashboard exposure before DDL.

Paused at required local credential entry. Private lab shut down cleanly. Personal db.sqlite3 size and mtime unchanged, read-only ledger still 0011. Final local totals 394 test executions passed, zero failed/skipped. Documentation and gated [Phase 5A handoff](PHASE_5A_HANDOFF.md) updated. No DNS, TLS or database session attempted against the project. Resume after owner confirms the local file is ready and dev-only Data API status. Run .venv/bin/python -m config.supabase_preflight without printing configuration or enabling shell trace. Stop on any mismatch. If verified, review effective grants, provision private roles and schema, inspect Django plan, then migrate, verify catalogs, run synthetic integration, permissions, latency and independent recovery before acceptance. No further authorization needed for the originally stated development scope.

Credential checkpoint. Protected fields validated. macOS CA correctly rejected the private issuer. Verified Supabase's official dashboard certificate source and installed its public CA only under ignored .audit/pg4c1, pinned ORBIT_PG_CA locally. TLS 1.3 hostname verification, read-only Session pooler login and database identity passed with independently supplied ref matching the username suffix on the Irish endpoint. PostgreSQL 17.12, stable session backend, vector available but not installed. No Orbit role, schema or table collisions, no public tables, no database-wide publication. REST root 401 without key is inconclusive on the dashboard toggle. Next verify private schema denial and restricted identities. No personal data sent.

Cloud provision checkpoint. Owner confirmed development only and Data API OFF. First provisioning attempt rolled back after checking the wrong subject for database CREATE. Corrected the check to inspect each role. Private orbit namespace and distinct logins provisioned. Four API roles and PUBLIC denied usage. Runtime cannot create in public/orbit, create schemas or assume migrator. Verified target on fresh connections, search_path orbit only. First plan reviewed 29 forward migrations to 0011, no reverse steps. Migration launched, inspect current ledger and never blindly retry on interruption.

Cloud migration accepted. 29 reviewed forward steps completed under the isolated migrator. No pending migrations, system and drift checks clean. Local/cloud catalog definitions matched 39 tables, 354 columns, 157 constraints, 166 indexes and 35 sequences. Fresh app counts before fixtures zero users, questions and attempts. Demo source from migration 0005 only. No PUBLIC/API ACLs or publication observed. Runtime granted selected DML without DDL, ownership or migration ledger rights. Next finish synthetic integration, recovery and latency. Do not re-provision or rerun migration bootstrap.

Synthetic cloud checkpoint. Disabled-password Demo owners only, 24 Demo questions, two attempts. Authentication accepted and rejected correctly. Two simultaneous submissions returned 302/200 with a single event and issue. Verified cross-owner denial, diagnostic snapshot, zero Reviewed evidence and blocked academic start. Rolled-back corrective cycle simulated four days and produced one delayed success and a seven-day interval. Coaching reimport deduplicated and plan persisted. Draft graph and staff-only invalidation tests under migrator rolled back without residual staff or review decisions. Runtime DDL/ledger probes denied. TLS negatives rejected bad CA and host. Warm planner median 7792.38 ms for 28 queries. Next compare a synthetic-only cloud logical backup against isolated test_orbit_lab, confirm actual results and update docs. No native pg_dump or production claim.

## Phase 4C.1 recovery · 27 December 2026

The exposed development DJANGO_SECRET_KEY was rotated across the three matching private profiles. Old signature rejected, no DB password or distinct SQLite key changed. On a new verify-full read-only migrator session, confirmed the owner-supplied project reference and Irish endpoint, PostgreSQL 17.12, one private schema and one consistent migration ledger. 29 migrations, no pending or partial steps, complete local schema match and four API roles excluded. Exactly two synthetic owners, no staff, usable logins or sessions. 24 Demo questions, two Demo attempts, one diagnostic, enrollment and plan. No cloud writes performed on recovery. Next complete final SQLite run, revalidate runtime and restore evidence. Existing mgaccept logs include the extra profile test and show 184 + 9 + 10 passing.

Recovery checkpoint 2. Collected final PostgreSQL process result from before interruption, 184 Django + 9 Chrome + 10 additional PostgreSQL tests passed with no skips. Fresh SQLite checks, drift, 184 Django and 9 Chrome passed. Ruff and JS syntax clean. Matched all 44 existing synthetic backup records in a fresh local restore, checked foreign keys and a generated ID. Full regression count 396 across backends, separate logical restore excluded. New cloud runtime read checks passed through owner/workspace isolation, awaiting live snapshot comparison.

Recovery checkpoint 3 · Phase 4C.1 accepted for synthetic development. Live cloud snapshot matched all 44 records in the protected logical backup. The runtime reconnected with the rotated key and rejected tampered signatures. Data API OFF was owner-confirmed and private permissions independently verified. Local lab stopped. No personal transfer, production release, commit, push or AI work. [Testing](TESTING.md) records 396 regression passes, zero failures/skips plus separate cloud and recovery checks. [Known issues](KNOWN_ISSUES.md) records the 7.79 s planner median and native disaster recovery gap. Use [Phase 5A handoff](PHASE_5A_HANDOFF.md) only with new direction. No further 4C.1 cloud provisioning, migration or fixture writes are needed.
