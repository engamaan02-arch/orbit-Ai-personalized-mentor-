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

## Phase 5A · offline foundation

Recovered 4C.1 baseline 184 Django + 9 Chrome per engine and ten PostgreSQL checks. SQLite ledger read-only 0011. Cloud metadata confirms vector listed, absent and no extension CREATE for runtime. No persistent writes. External adapters remain disabled. Next gateway and quota reservations, synthetic ingestion, retrieval, dual regressions and handoff.

1. Added an offline-only registry, typed provider contract, capability discovery, deterministic quote and local feature-vector adapters. No paid/API path. No new tests yet. Next add locked quota reservations, circuit state and validated execution before exposing any view.

Phase 5A checkpoint 2 · Usage reservations, circuit state and the additive intelligence.0001_foundation migration generated against study.0011. No migrations applied to persistent stores. Tests pending. Next implement documents.py, live source review gates and bounded extraction before indexing.

Phase 5A checkpoint 3 · Staff source gate, bounded text/Markdown/PDF processing, chunk versions and independent review implemented. No tests run yet. Next implement version-bound vector batches, retrieval and the citation contract. Keep both persistent databases unchanged.

Phase 5A checkpoint 4 · Offline 256/128 feature vectors, batched indexing, model-bound hashes, authorized candidate filters and exact portable/optional pgvector ranking implemented. pgvector unavailable on hosted runtime, no extension changes made. Tests pending. Next build grounded responses and UI, then exercise isolation and invalidation.

Phase 5A checkpoint 5 · Authenticated /ai/ form, minimized owner context, live eligibility, guarded extractive answer, language-specific guidance, owner usage and ID-only response cache added. No acceptance claimed. Next run intelligence tests, migration preservation, browser checks, then both backend suites and docs.

Phase 5A checkpoint 6 · Both disposable forward rehearsals preserved 110 auth/study rows across six additive tables. Targeted SQLite 18 foundation cases plus benchmark passed, Chrome passed separately after loopback permission. PostgreSQL 18 foundation + quota race + upgrade + benchmark passed. Next harden eligibility and caches, rerun affected tests and complete regression, lint, provider and handoff documentation.

Phase 5A checkpoint 7 · Final common suites passed 207 Django and 10 Chrome on each backend plus 12 PostgreSQL checks, total 446 with zero failures or skips. Separate benchmarks and both 110-row upgrade rehearsals passed. Lab returned to the 29-migration baseline and stopped. Finish docs and gates. No external calls, persistent migration or paid configuration authorized.

Phase 5A offline acceptance complete · [Results](AI_EVALUATION.md), [security](AI_SECURITY.md), [provider decision](AI_PROVIDER_SETUP.md) and [handoff](PHASE_5A_HANDOFF.md) recorded. Personal SQLite read-only ledger remains 29 including study.0011_coaching, zero intelligence migrations, size and modification time unchanged. Hosted development was queried for metadata only. No external AI, paid configuration, deployment or personal transfer. Next request separate Phase 5A.1 target authorization before backup, restore, rehearsal and any persistent migration. Keep academic and network gates closed.

## Phase 5A.1 recovery · 27 December 2026

1. Recovered 446 passes from logs (207 + 10 per backend and 12 PostgreSQL extras). Stopped personal 8000, verified no open handle. A stale app name in the private rehearsal helper stopped the first plan before execution. Corrected it and used a fresh verified SQLite API backup at backups/pre-5a1-20261227-192813-IST/db.sqlite3. Independent restoration, rehearsal, personal application and final checks passed. All 237 prior rows across 39 tables preserved exactly including keys and relationships. Six empty tables, six content types, 25 permissions and one ledger row added. Protected fingerprints alongside backup. Ledger 29 → 30, study.0011 and intelligence.0001, no pending migrations. Do not reapply. Next compare protected hosted baseline, verify API and roles, rehearse upgrade and execute only on exact match. No provider calls.

2. Cloud migration acceptance · Owner reconfirmed Data API OFF and development only. Verified both Ireland Session profiles and verify-full TLS. Existing 44 synthetic rows matched protected backup twice and were restored into a separate local pre-AI schema, then matched again after rehearsal. Only intelligence.0001 applied atomically to orbit with DDL owner. 39 → 45 tables, ledger 29 → 30. All 240 prior rows including metadata matched fingerprints. Protected logical backup and fingerprints in .audit/phase5a1/cloud-20261227-193419. Runtime AI writes limited to quota reservations and finalization. No additional extension yet. Local pgvector 0.8.2 lab passed typed and end-to-end exercises. Next install private hosted extension only if absent, verify fresh connections and rollback-only probes.

3. Native acceptance · pgvector 0.8.2 installed via bootstrap only into new private orbit_vector schema with USAGE for application roles. Fresh runtime probe verified typed vector(256) input, rejection, dimensions, exact cosine order 2,3,1, usage finalization and denial checks. Migrator synthetic RAG transaction passed including portable parity and stale edition checks. Both rolled back, AI tables empty and historical fingerprints unchanged. Canonical storage stays JSONB. Next finalize native lab reproduction and regression.

4. Provider eligibility · Documentation reviewed 27 December 2026. Gemini audience restriction, Groq account/region and privacy controls unresolved. External routes remain disabled and ₹0 spent. No eligible remote embeddings. Updated [provider checkpoint](AI_PROVIDER_SETUP.md). Do not request keys or dispatch network requests. Finish regression counts and handoff.

5. Regression acceptance · Fresh final 447/447 local passes, no failures/skips (207 Django and 10 Chrome per backend, 12 extra PostgreSQL checks, one native workflow). Separate cloud probes passed. Final catalog showed 30 migrations, 45 tables, 28 valid AI indexes and restricted UPDATE grants. SQLite fingerprints reconfirmed after restart. Loopback 8000 login redirect passed, separate preview processes untouched, private lab stopped. See [testing](TESTING.md) and [handoff](PHASE_5A_HANDOFF.md). No persistent migration remains. Next resolve specialist content and provider eligibility before any separate synthetic smoke-test request. No Phase 5B, deployment, commits or external model calls.

## Phase 5A.2 · activation preparation

Verified the local offline-only registry, provider research, private file protections and inert Groq placeholders. Five focused SQLite checks passed. No external inference, billing, persistent database changes or Phase 5B. [Next steps and authorization gate](AI_PROVIDER_SETUP.md#phase-5a2-activation-checkpoint--27-december-2026). The prior 447 results remain historical.

## Phase 5A.3 · 28 December 2026

Recovered offline services. Owner confirmed the Free organization, no paid mechanism, adult India account and model access. Added a context-local synthetic Groq route, private credential loader, fixed HTTPS transport, one-shot budget journal, schema and citation validation, and integration tests. No student web route can use Groq. Focused 31 and SQLite common 215 passed. External requests still zero. Before any live test require Data Controls confirmation and a valid private key file. Never re-run if .audit/phase5a3/live.jsonl exists. Next verify PostgreSQL, browser, native results and record provider status.

Phase 5A.3 final checkpoint · Owner confirmed Free status, ZDR, local configuration and ₹0 charge. Five synthetic Groq requests consumed. Basic, JSON and Hinglish grounded checks passed. Science marker and first grounded answer failed. Continued only unattempted cases. No retries, no live budget left. Third response usage validated but not persisted. Fixed accounting and added offline tests. See AI_EVALUATION.md for counts and bounds. Fresh local 468/468 including native pgvector and mocked integration. No persistent migrations or uploads. Disposable cluster stopped. Keep .audit/phase5a3/live.jsonl intact. Next use only mocks to review response quality until new explicit authorization. No Phase 5B.

## Phase 5A.4 investigation

Recovered the prior 468 local passes and 3/5 live acceptance. See [failure analysis](AI_EVALUATION.md) for known validation branches and missing evidence. No new remote allowance. Next run deterministic rejection reproductions before changes, repair accounting and validation, then run isolated acceptance.

Phase 5A.4 offline repair checkpoint · All four synthetic regression reproductions failed before fixes. The new journal separates reservation, provider usage and validation. Gateway settlement preserves partial counters and locks the current reservation. Worked-equation and exact quoted-source checks fail closed. Focused SQLite suite passed 51 tests with mock transport. Full SQLite, PostgreSQL, Chrome and native offline runs started. Inspect .audit/phase5a4/{sq,mg}accept*.log and stop the verified loopback lab after testing. The previous live journal is closed. No additional external call is authorized.

## Phase 5A.4 final offline checkpoint · 28 December 2026

505/505 fresh local executions passed with no failures or skips. See [test breakdown](TESTING.md#phase-5a4--28-december-2026). The PostgreSQL test database was removed and the verified lab stopped. Checks, drift, lint, formatting and JS syntax passed. No persistent database changes or external sends. Historical live acceptance remains 3/5. Third-response usage remains unknown. Fixed usage preservation and duplicate settlement offline. Closed-form science and source binding checks passed under mocks. [Next action](PHASE_5A_HANDOFF.md#phase-5a4-recovery-checkpoint--28-december-2026) requires separate authorization. No Phase 5B, deployment or academic acceptance.
## Phase 5A.4 authorized targeted retest · 28 December 2026

Owner reconfirmed Groq Free, paid billing off and ZDR and authorized exactly two synthetic requests. A fresh exclusive journal at `.audit/phase5a4/live_retest.jsonl` recorded exactly two reservations, two usage events and two successes. Science returned `I = 6 V / 3 ohm = 2 A` with 115 input and 51 completion tokens. English grounded RAG returned `The synthetic circuit has a voltage of six volts.` with the retrieved source citation, 182 input and 46 completion tokens. Both passed application validation. Total new provider reported usage was 297 input and 97 completion tokens. Historical 5A.3 science usage remains unknown. The provider did not report a currency amount. The owner confirmed the Free organization with paid billing off, but console spend for these two requests has not been independently viewed.

The first two local invocations stopped before network send on an unset native test flag and private directory permissions. They created no reservation journal or Groq request. After correction the disposable PostgreSQL test passed 1/1 and was removed by Django. The loopback server was stopped. A focused 29/29 offline test run passed after the two slot guard change. The prior 505/505 offline run remains valid for unchanged services. No personal or Supabase database was touched. No additional external request is authorized. Academic pilot and Phase 5B remain blocked.

## Phase 5A.5 implementation checkpoint · 28 December 2026

Reviewed current Google official pricing, model metadata, regions, quotas, billing, REST and terms. Added the disabled Gemini Flash-Lite adapter, synthetic route classification, versioned profile, provider selection using existing gateway, fixture metering and shared RAG. Google permits the listed model on the Free tier, but active quota is account-specific and the service's minor audience restriction blocks this student-facing application. The ignored owner-only .env.ai has disabled Gemini model settings and a pre-existing nonempty Gemini credential field. Missing placeholders were added without replacing existing fields. The Groq fields were preserved. Credential validity was not tested. Focused mock acceptance passed. Full isolated tests are underway. No external inference, persistent migrations or media transmission. See AI_PROVIDER_ROUTING.md, AI_PROVIDER_SETUP.md and AI_EVALUATION.md.

## Phase 5A.5 final offline checkpoint · 28 December 2026

Offline multi-provider acceptance passed. Full recorded executions 533/533 (248 Django and 10 Chrome per backend, 14 PostgreSQL extra, 3 native). Final affected 65/65 on each engine after thought signature normalization, overlapping full tests. Both database system and migration drift checks passed, Ruff and JS checks passed. Private PostgreSQL lab verified unchanged with zero auth users and 29 baseline migration records, disposable test DB vanished and lab stopped. No persistent schema or data changes, no new Groq or Gemini requests and no API expenditure incurred by this milestone.

Next only if owner confirms eligibility for a separate adult developer test, standing free project, paid billing off, project-model quota and unpaid data handling, verify that the existing local key belongs to that eligible project and obtain explicit authorization for up to three synthetic requests. The live guard remains hard disabled pending reviewed exclusive runner. Gemini student-facing integration remains blocked by Google terms. Image and PDF workflow is a future contract. No Phase 5B.

## Phase 5A.6 preparation checkpoint · 28 December 2026

The owner confirmed eligible adult developer status, Google AI Studio Free project, billing off, available quotas and unpaid-data handling. Verified actual local Gemini credential loading with socket connections blocked and no key output. Model gemini-3.1-flash-lite and live-disabled guard passed. No credential authentication request or other external API call occurred. Proposed batch is three fixed text/JSON/native RAG requests and a conditional fourth in-memory synthetic image request, capped at 5,000 reserved input and 1,600 maximum completion tokens total, zero retries. The image adapter and exclusive live runner must pass offline checks before sending. See AI_EVALUATION.md for acceptance conditions. Await separate permission and confirm sufficient quota for the expanded batch. No database change or Phase 5B.

## Phase 5A.6 authorized Gemini acceptance · 28 December 2026

The owner confirmed the Free project and expanded quota and explicitly authorized four isolated synthetic Gemini requests. Implemented and mocked the fixed in-memory RGB PNG fixture, strict structured image answer, and exclusive one-shot runner. Offline affected suites passed 68/68 on SQLite and 68/68 on PostgreSQL. Three native vector checks passed. The mocked four-case runner verified the aggregate reservations (5,000 input and 1,600 completion), fifth-call refusal and stop-on-first-error behavior.

Actual live batch on gemini-3.1-flash-lite passed all four scenarios. Basic returned ORBIT, JSON returned {"answer":"blue"}, native RAG returned the exact synthetic circuit voltage sentence with C1 bound to the local retrieved chunk, and image returned {"shape":"square","color":"blue"}. Exactly four reservations, four usage events and four successes are preserved in the mode-0600 .audit/phase5a6/live.jsonl journal. Provider totals were 1,164 input and 61 completion, including zero reported thought tokens. No retries, fallback or Groq calls. Free and billing-off status were owner confirmed, and the API did not report currency charges. No independent billing receipt was inspected.

The isolated PostgreSQL test passed 1/1 with four subchecks, database teardown passed and the verified lab was stopped. Default external activation remains disabled. No personal or Supabase database changes. The allowance is consumed, never replay the journal. Engineering acceptance covers fixed developer fixtures only. Academic pilot remains blocked and Phase 5B requires separate direction.

## Phase 5B.0 · mentor architecture blueprint · 28 December 2026

Documentation only — no application code, migrations, dependencies, DB writes, test reruns, external calls, or commits. Created [PHASE_5B_IMPLEMENTATION_PLAN.md](PHASE_5B_IMPLEMENTATION_PLAN.md) covering mentor orchestration, reused `study`/`intelligence` services, proposed `intelligence.0002_mentor` schema, minimized data-egress rules (`DataClass.PRIVATE` stays offline-only), memory vs verified evidence separation, 9 teaching modes, assessment-leak guard, `/mentor/` interface states, 14 synthetic acceptance scenarios, minimum reviewed content pack, and staged 5B.1–5B.7 checkpoints. Updated [AI_MENTOR_INTEGRATION_CONTRACT.md](AI_MENTOR_INTEGRATION_CONTRACT.md). Academic pilot, Gemini student-facing activation, Groq student-data transfer, and ₹0 external budget remain unchanged gates. Phase 5B implementation has not started.

## Phase 5B.1–5B.5 · offline mentor acceptance · 28 December 2026

Implemented additive `intelligence.0002_mentor` (6 models, no `StudentMediaUpload`), `mentor_modes.py` (9 teaching modes + deterministic strategy), `mentor_memory.py` (bounded memory, idempotent `request_id`, edit/delete/retention, feedback), `mentor_context.py` (minimized read-only `study` reads, `DataClass.PRIVATE`), `mentor_validate.py` (assessment lock, reserved-item leak screen, citation & mastery-claim guards, static proposals), `mentor.py`, `/mentor/` UI (`mentor_views.py`, `mentor.html`, `mentor.{css,js}`), and read-only `MentorFeedbackAdmin`.

- **Checkpoints 1–4:** Schema/memory, context/validation, orchestration/9 modes, and responsive `/mentor/` UI implemented with safe internal redirects and KaTeX (`trust: false`).
- **Checkpoint 5 (isolated acceptance):** Fixed cross-test `LocMemCache` isolation in `test_mentor.py`, updated `rehearsal.py` plan/table assertions (`12` additive tables from `study.0011`), and added `auth` migration to `mentor_postgres_checks.py`. Final **582/582 passed, 0 failed, 0 skipped** (`270` Django + `11` Chrome on SQLite; `270` Django + `17` PG extras/concurrency/upgrade + `3` native `pgvector 0.8.2` + `11` Chrome on PostgreSQL 17.12). Ruff (`104` files) and all 4 JS syntax checks passed. Benchmark: `context_build` 7.50 ms / 16 SQL, `mentor_ask_persist` 22.65 ms / 58 SQL. Private PG lab stopped.
- **Persistent state:** Personal `db.sqlite3` untouched (`761856` bytes, mtime `1798379899`, 30 migrations). Supabase dev untouched. Zero external AI calls, ₹0 spend, no commits/pushes. See [MENTOR_EVALUATION.md](MENTOR_EVALUATION.md) and [PHASE_5B_HANDOFF.md](PHASE_5B_HANDOFF.md). Next requires separate **5B.6** authorization.

## Phase 5B.6 · controlled database upgrade & acceptance · 28 December 2026

Applied **only `intelligence.0002_mentor`** to both personal `db.sqlite3` and Supabase dev (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, zero external AI calls, ₹0 spend, zero personal data transferred).

- **Personal SQLite:** Backup `backups/pre-5b6-20261228-011910-IST/db.sqlite3` (`761856` bytes, mode `0600`). Restore & rehearsal passed. Upgraded `30 → 31` migrations / `45 → 51` tables; `42/42` data tables exact match, `6` new empty Mentor tables, integrity `ok`, FK `[]`.
- **Supabase dev:** Logical backup `.audit/phase5b6/cloud-20261228-012218-IST/` (`272` rows, mode `0600`). Restored `44` non-metadata rows into local PG `pre5b6_restore` & rehearsed `0002_mentor`. Upgraded `30 → 31` migrations / `45 → 51` tables (`constraints 185→207`, `indexes 194→221`). Granted minimal DML on 6 new Mentor tables + sequences to `orbit_runtime`; `PUBLIC` & 4 API roles revoked/denied (`24/24`). Native `pgvector 0.8.2` cosine order `[(2, 1.0), (3, 0.6), (1, 0.0)]` passed in rolled-back probe.
- **Local acceptance:** Non-destructive authenticated `/mentor/` probe returned HTTP 200 (`AI disabled`, `0` rows written). Local server restarted at `http://127.0.0.1:8000/`. Local PG lab stopped. See [PHASE_5B6_MIGRATION_ACCEPTANCE.md](PHASE_5B6_MIGRATION_ACCEPTANCE.md). Academic pilot, external student AI, and Phase 5C remain blocked/unstarted.

## Phase 5C · offline Question Intelligence acceptance · 28 December 2026

Implemented additive `intelligence.0003_question_intelligence` (`GenerationRequest`, `QuestionCandidate`, `CandidateReviewEvent`), 9 generation strategies + uncalibrated difficulty estimator (`qi_strategies.py`), Physics/Chemistry/Biology/distractor screening (`qi_screening.py`, incl. atom & charge balance), local family/duplicate/paraphrase detection (`qi_family.py`), review separation + idempotent pending-only handoff to `study.imports.commit()` (`qi_service.py`), staff-only `/qi/` workspace (`qi_views.py`, `templates/qi/*.html`, `qi.css`), read-only admin, and acquisition toolkit ([ACADEMIC_CONTENT_ACQUISITION.md](ACADEMIC_CONTENT_ACQUISITION.md)).

- **Bugs caught & fixed:** Chemistry `side.split("+")` broke ionic charges like `Fe2+` → switched to `re.split(r"\s+\+\s+", side)`. Duplicate `18/18 == 1 mol` Chemistry fixture distractor caught by our own screening engine! PostgreSQL `select_for_update()` on nullable `source_scope` → switched to `select_for_update(of=("self",))`. Fixed concept dropdown selection in `qi_browser_checks.py` and body keyword in `qi_postgres_checks.py`.
- **Verification:** **608/608 passed, 0 failed, 0 skipped** across SQLite + PostgreSQL 17.12 + native `pgvector 0.8.2` + Chrome (`390×844` & `1440×900`). Rehearsal: `110` rows unchanged, `15` additive tables. Ruff (`114 files formatted`) clean. Private PG lab stopped.
- **Permissions tightened:** `db.sqlite3` `0644 → 0600` (`integrity: ok`, `31` migrations), `.audit/` `0755 → 0700` (`backups/` already `0700`, backup `integrity: ok`).
- **Persistent DBs untouched:** Both `db.sqlite3` and Supabase dev remain at **31 migrations / 51 tables** (`intelligence.0003_question_intelligence` pending separate authorization). Zero external AI calls, ₹0 spend, zero academic approvals, no commits/pushes, Phase 6 not started. See [PHASE_5C_HANDOFF.md](PHASE_5C_HANDOFF.md) and [QUESTION_INTELLIGENCE_EVALUATION.md](QUESTION_INTELLIGENCE_EVALUATION.md).

## Phase 5C.1 · controlled QI upgrade & Phase 5D plan · 28 December 2026

Applied **only `intelligence.0003_question_intelligence`** to both personal `db.sqlite3` and Supabase dev (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, zero external AI calls, ₹0 spend, zero personal data transferred, zero academic approvals).

- **Personal SQLite:** Backup `backups/pre-5c1-20261228-013843-IST/db.sqlite3` (`872448` bytes, `0600`), restore & rehearsal passed. Upgraded **`31 → 32` migrations / `51 → 54` tables** (`48/48` data tables exact match, metadata `+13` perms / `+3` CT / `+1` mig, `db.sqlite3` mode `0600`).
- **Supabase dev:** Logical backup `.audit/phase5c1/cloud-20261228-013857-IST/` (`303` rows, `0600`), restored `44` non-metadata rows into local PG `pre5c1_restore` & rehearsed `0003`. Upgraded **`31 → 32` migrations / `51 → 54` tables** (`constraints 207→226`, `indexes 221→260`, `48/48` data tables exact match). Minimal DML granted to `orbit_runtime`; `12/12` API-role denials, DDL/ledger denied, native `pgvector 0.8.2` cosine order verified `[(2, 1.0), (3, 0.6), (1, 0.0)]`. Local PG lab stopped.
- **Verification:** Focused post-upgrade SQLite regression **64/64** (`3.172 s`, overlaps historical `608/608`); auth probe verified student `/qi/` → `403`, `/mentor/` → `200` (`AI disabled`), temp staff `/qi/`, import, coverage, admin → `200`. Local server restarted at `http://127.0.0.1:8000/`.
- **Phase 5D prepared (read-only docs only):** Created [PHASE_5D_CONTENT_POPULATION_PLAN.md](PHASE_5D_CONTENT_POPULATION_PLAN.md) & [PHASE_5C1_MIGRATION_ACCEPTANCE.md](PHASE_5C1_MIGRATION_ACCEPTANCE.md). Verified exact inventory: `24` Demo questions only, `0` pending/approved, `0` syllabus versions, `0` docs/chunks/embeddings. Phase 5D ingestion & Phase 6 not started.

## Phase 5D.1 · official syllabus verification & content staging · 28 December 2026

Verified via public web research: **official NEET UG 2027 syllabus is NOT yet published** (28 Dec 2026); `nmc-2026-map2` (`2025-12-22`, SHA-256 `39dbf788...`, `50` units, `99` topics, `265` concepts, `14` edges) remains **provisional**. Verified NCERT terms **strictly prohibit** republication, redistribution, digital packages, and hosting without MoA (**blocked for ingestion**). Documented NTA PYQ archive (rights pending), OpenStax (check exact per-book CC license), PhET (`CC BY-NC 4.0`, link-only), and Orbit Original (preferred).

- **Staging & manifests:** Created ignored `.audit/content-staging/` (`0700`) with subdirs, staged provisional `nmc-2026.json`, `neet-nmc-2026.pdf`, `diagnostic_candidates_9_unreviewed.csv`, `source-registry.json`, `p0-pilot-inventory.json`, and `checksums.json` (`0600`).
- **Disposable rehearsals:** `nmc-2026-map2` imported cleanly & idempotently on both `:memory:` SQLite and PG 17.12 (`3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts reusing `ohm`/`mole`/`cell`, `14` candidate edges, `Reviewed` scope empty). Local PG lab stopped. `diagnostic_candidates.csv` (9 drafts) previewed in-memory (`0` errors, `9` unverified-source warnings).
- **Persistent DBs untouched:** Both `db.sqlite3` (`0600`) and Supabase dev remain at **32 migrations / 54 tables / 24 Demo Qs / 0 approved**. Zero external AI calls, ₹0 spend, zero commits/pushes. See [PHASE_5D1_HANDOFF.md](PHASE_5D1_HANDOFF.md).

## Phase 5D.2 · 28 December 2026 · Actual Academic Knowledge Base Population
- Backed up personal `db.sqlite3` (`backups/pre-5d2-20261228-015042-IST/db.sqlite3`, SHA-256 `dcf22445...`, integrity `ok`, `0` FK errors) and rehearsed syllabus import on a restored disposable copy before persistent import.
- Imported provisional `nmc-2026-map2` syllabus into personal `db.sqlite3` (idempotent repeat verified: `Already imported`): `3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts (`ohm`/`mole`/`cell` reused), `14` candidate edges (`0` reviewed).
- Registered `8` new `AcademicSource` records (`9` total, all unverified; NCERT/NTA/NMC/OpenStax `can_import=False`).
- Verified OpenStax 2e (*College Physics 2e*, *Chemistry 2e*, *Biology 2e*) live official prefaces: all **CC BY-NC-SA 4.0** with explicit **AI/LLM ingestion restriction** without prior written permission. Downloaded 3 chapters (`§20.2`, `§3.1`, `§4.3`) strictly as `EXCLUDED_HUMAN_REFERENCE_ONLY` snapshots (`2.27 MB` total).
- Extracted `Orbit_NEET_Starter_Content_Pack.zip` safely (`33` draft MCQs, `3` short notes, `6` sources). Enriched all `33` starter drafts + linked `7` conceptual overlaps in `examples/diagnostic_candidates.csv` (`9` items) + authored `36` original priority chapter drafts (`12` Phy, `12` Chem, `12` Bio). Screening: `38 Passed`, `40 Warnings`, `0 Failed`; dedup: `0` fp/shape duplicates, `0` cosine `>= 0.85`. Imported all **`78` as `Pending`** (`71` distinct families; P0: `35` independent families / `42` Qs). **`0` Approved.** Demo `24` preserved identically.
- Authored **`21` original Orbit lesson docs** (`6` P0 EN+Hinglish + `15` priority chapter summaries), generated **`94` chunks** and **`94` local 256-dim embeddings** (`offline/feature-hash/1/256`, ₹0), plus `1` formula sheet and `4` consolidated review packets. Updated `docs/ACADEMIC_COVERAGE.csv` (`265` rows).
- Verified disposable end-to-end RAG ingest → dual review → index → hybrid retrieval (`15/15` non-`demo-v1` docs, `46` chunks, `46` embeddings; exact Phy/Chem/Bio hits). Caught `demo-v1` concept version block on reused `ohm`/`mole`/`cell` (`6` P0 docs).
- Focused tests: `manage.py check` clean; `50/50` (`study.test_content`, `study.test_graph`, `intelligence.test_qi`, `2.457 s`) + `46/46` (`intelligence.tests`, `intelligence.test_mentor`, `study.test_database`, `2.364 s`). All historical personal tables exact SHA-256 match. External AI calls: `0`, spend: ₹0, commits/pushes: `0`. See [PHASE_5D2_HANDOFF.md](PHASE_5D2_HANDOFF.md).

## Phase 5D.3 · 28 December 2026 · Academic Knowledge Engine & JSON Content Foundation
- **Provenance fix (zero migration):** Updated `intelligence/documents.py` so reused stable concepts (`ohm`, `mole`, `cell` retaining `concept.version='demo-v1'`) qualify for `Reviewed` docs once their `SyllabusNode` placement is `Reviewed` inside an `Official`/`Provisional` syllabus (`version.pk != 'demo-v1'`), recording `concept_origin_version`, `syllabus_version`, and `reused_from_demo`. Historical `demo-v1` untouched.
- **New modular architecture:** Added `intelligence/academic_schema.py` (11 versioned JSON schemas v1.0 + SHA-256 envelope), `intelligence/exam_analytics.py` (deterministic historical analytics + `data_origin='synthetic'` guard), `intelligence/academic_tools.py` (12 read-only owner-scoped tools delegating to existing engines), `study/management/commands/setup_academic_staff.py`, `intelligence/management/commands/ingest_pending_lessons.py`, and `intelligence/test_phase5d3.py`.
- **Zero-cost bilingual & formula retrieval:** Expanded controlled English/Hindi/Hinglish scientific synonyms in `intelligence/providers.py` (keeping `offline/feature-hash/1/256` stability), added heading-aware lexical boost + `search_formulas()` in `intelligence/retrieval.py`. Fixed plural/irregular stem matching in `intelligence/qi_screening.py` (`explanation_alignment` warnings dropped `7 -> 1`).
- **Backup, staff groups & content expansion:** Created `backups/pre-5d3-20261228-020129-IST/db.sqlite3`. Configured `content_uploader` (`11` perms) & `academic_reviewer` (`7` perms) groups (`0` users elevated, `0` passwords created). Authored `15` additional original lessons (`36` total, `124` chunks & local embeddings), `45` new Pending MCQs (`123` Pending / `116` distinct families / `0` Approved / `24` Demo untouched), `22` formula records, `21` misconception records, **`70` covered Concept Knowledge JSON records** (exceeding the 50-objective checkpoint), `13` round-trip verified JSON packs, and a coverage-driven `10,000`-question allocation manifest. Updated `docs/ACADEMIC_COVERAGE.csv` (`70/265` covered).
- **Verification:** `13/13` pre-existing personal tables exact SHA-256 match, `integrity=ok`, `0` FK errors. Disposable 36-lesson RAG benchmark: **`9/10` exact top-1 / `10/10` concept-level hit**, `21.87 ms` avg, `18.3` SQL queries avg. Ruff clean across 10 files. **`103/103`** Django tests passed (`3.033 s`). External AI calls: `0`, spend: ₹0, commits/pushes: `0`, Supabase unchanged. See [PHASE_5D3_HANDOFF.md](PHASE_5D3_HANDOFF.md).

## Phase 5D.4 · 28 December 2026 · Large-Scale Content Expansion & Historical Metadata
- Verified owner-created least-privilege staff accounts on personal `db.sqlite3`: `orbit_uploader` (`content_uploader`, `add_doc=True, rev_doc=False`) and `orbit_reviewer` (`academic_reviewer`, `add_doc=False, rev_doc=True`). `student` & `demo` untouched.
- Pre-5D.4 backup: `backups/pre-5d4-20261228-021130-IST/db.sqlite3` (`1,376,256` bytes, SHA-256 `c5682420...`).
- **Persisted actual Pending RAG corpus in personal `db.sqlite3`:** `manage.py ingest_pending_lessons` (dry-run → ingest → idempotent repeat `0 ingested, 36 already current`) → **`36` Pending `Document` rows, `124` `Chunk` rows, `124` local 256-dim `Embedding` rows (`₹0`)**. `scope_docs('Reviewed') == []`, `scope_docs('Demo') == []`.
- **Large-scale Pending MCQs:** Imported 3 resumable chapter-wise batches (`batch-phy-5d4`: 132, `batch-chem-5d4`: 128, `batch-bio-5d4`: 130) → **`513` Pending MCQs (`506` distinct families; `537/537` unique fingerprints & shapes; `0` dupes; `0` Approved; `24` Demo untouched)**. Screening: `235 Passed`, `278 Warnings`, `0 Errors`.
- **Structured datasets expanded:** **`90` formulas** (`formulas-complete.json`), **`65` pedagogically plausible misconceptions** (`misconceptions-complete.json`), **`265` Concept Knowledge records** (`concepts-all-265.json`). Live coverage: **`209/265` objectives (`78.9%`)** — `33` substantive (`doc+Q`), `176` partial, `56` uncovered.
- **Historical NEET/AIPMT timeline (2010–2026):** Researched and recorded **`23` verified sessions** in `docs/NEET_HISTORICAL_ACQUISITION_MATRIX.csv` and `historical-exams-verified-metadata.json` (`papers_acquired=0`, `answer_keys_acquired=0`, rights pending).
- **Evaluations & fresh dual-backend regression:** **100-query retrieval eval:** `83/90 (92.2%)` Top-1, `86/90 (95.6%)` Top-5, `10/10` off-topic rejected, `12.13 ms` avg, `20.9` avg SQL. **SQLite:** **`103/103`** (`2.670 s`). **PostgreSQL 17.12 (`127.0.0.1:55432`):** **`103/103`** (`4.566 s`, closed Phase 5D.3 PG gap). `13/13` personal tables exact SHA-256 match, `integrity=ok`, `0` FK errors. External AI calls: `0`, spend: ₹0, Supabase unchanged, commits/pushes: `0`. See [PHASE_5D4_HANDOFF.md](PHASE_5D4_HANDOFF.md).

## Phase 5E · 28 December 2026 · Comprehensive Historical NEET Intelligence Engine
- **Verified timeline expanded (`2005–2026`):** `33` real AIPMT/NEET sessions in `docs/NEET_HISTORICAL_ACQUISITION_MATRIX.csv` + `historical-exams-verified-metadata.json` (`NEET-2026-INIT` corrected to `cancelled_probe_ordered`, `NEET-2026-RE` to `conducted_reexam`). Primary official NTA copyright page saved (`nta-nic-copyright.html`, `80,089` bytes) confirming prior permission required (`permission_required_prior_to_ingestion`). `0` papers/keys acquired.
- **New modules:** `intelligence/historical_pipeline.py` (key version resolution, scoring, cross-language/paper deduplication, 15-type taxonomy, difficulty heuristic, chronological backtesting), `intelligence/historical_views.py` + `templates/historical/dashboard.html` (`/historical/` staff-only, `403` for students), `analyse_exam_metadata()` in `intelligence/exam_analytics.py`, and `intelligence/test_phase5e.py`.
- **Parallel expansion (personal `db.sqlite3`, `2.51 MB`, `0600`):** Added `22` new original chapter docs (`p13–p20`, `c10–c20`, `b8–b10`) → **`58` Pending docs, `170` chunks, `170` local embeddings (`₹0`)**. Added `56` placeholder gap stubs (`p5e-gap-*`, explicitly NOT counted as substantive!). Total Qs: `593` (`24` Demo + `513` real authored Pending MCQs / `506` families + `56` gap stubs + `0` Approved). Live coverage: **`55` substantive (`doc+authored Q`), `154` partial, `56` stub-only**. Re-screen of `513` authored MCQs against `58` docs: **`244 Passed`, `269 Warnings`, `0 Errors`** (`bio_unsupported_claim` dropped `96 → 84`).
- **Verification:** `pre-5e-20261228-022024-IST` backup; `13/13` personal tables exact SHA-256 match, `integrity=ok`, `0` FK errors. Ruff `5/5` clean, `manage.py check` 0 issues. **Fresh dual-backend:** **SQLite `108/108` (`3.523 s`)**, **PostgreSQL 17.12 `108/108` (`4.973 s`)**. External AI calls `0`, spend ₹0, Supabase unchanged, commits/pushes `0`. See [PHASE_5E_HANDOFF.md](PHASE_5E_HANDOFF.md).

## Orbit 10K candidate pack staging

Verified the owner-added `docs/Orbit_NEET_10K.zip` against the Downloads original. ZIP CRC and all 9 manifest checksums passed. Extracted 10 files into ignored owner-only `.audit/content-staging/orbit10k/`, and added an exact ignore rule for the archive containing answer keys. The bundle contains 10,000 draft candidates (2,500 Physics, 2,500 Chemistry, 5,000 Biology), 115 declared families and 580 local concept IDs. All are marked unreviewed and hidden. Structural screening found zero invalid options or answer indices, duplicate codes, normalized stem collisions or existing question-code collisions. No local concept ID directly matches the current taxonomy. No academic correctness or permission review has occurred. An explicit mapping, family-aware duplicate screening and disposable import rehearsal are needed before a separately authorized persistent import. No personal or cloud database writes, bundled scripts executed or external API calls.

## Phase 5E.1 implementation checkpoint · 28 December 2026

Recovered prior audit and staged archive. Implemented corrected academic tool calls, assessment guards, rights and dummy-coverage safeguards, provenance reissue through canonical ingestion, changed embedding identity for the changed alias vocabulary, historical paper-scoped keys, disjoint chronological holdout and variant bookkeeping. Private 10K adapter, mapping and screening ran on the entire archive. All 10,000 structurally valid. 2,725 Guided candidates eligible with warnings for isolated import; 7,275 quarantined, including 5,000 Biology items without independent source evidence. 471 high, 97 medium, 2 ambiguous, 10 unmapped identifier candidates. No approval. Independently recalculated all 2,500 numerical items against their frozen stem templates and checked 7,500 association items for consistency with their supplied notes.

SQLite restored private rehearsal and isolated PostgreSQL import both passed 2,725 rows, 63 preserved families and 11 atomic batches, repeated identical import unchanged. Personal SQLite SHA-256 matched before and after restored-copy rehearsal; 9 protected history table fingerprints matched. 25 original mini-lessons and 25 Guided draft MCQs staged for 56 prior placeholder objectives. Private reports and exact canonical pack under .audit/phase5e1/reports. Next final tests underway, documentation and lab teardown pending. Cloud disconnected, AI disabled. No persistent writes, external inference or Phase 5F.
- **Phase 5E.1 final wrap-up (Antigravity):** Audited Codex's completed Phase 5E.1 work, verified all logs & `summary.json`/`coverage_summary.json`, confirmed Ruff `26/26` clean, confirmed personal `db.sqlite3` byte-identical (`SHA-256 1273d597e05509aa3cc77110e3e47e8044c37f79006ca51dba699fa2d20f9283`), stopped the leftover local PostgreSQL 17.12 lab (`PID 4639`) cleanly, and updated `docs/TESTING.md` & `docs/KNOWN_ISSUES.md`. Zero external AI calls, ₹0 spend, Supabase untouched, no commits/pushes, no Phase 5F started.

## Phase 5E.2 · Controlled Content Import, Recovery & Expansion · 28 December 2026

- **Mapping recovery (`orbit10k-map-2`):** Updated `intelligence/orbit10k.py` (`+5` High mappings: `471 → 476`; `Medium`: `97 → 94`; `Unmapped`: `10 → 8`; `Ambiguous`: `2`), recovering **`+250`** eligible P/C Guided candidates (**`2,725 → 2,975`**: Physics `1,453`, Chemistry `1,522`, Biology **`0`**). Enforced strict same-unit rule (`c18.5/6/7` left `Unmapped`) and avoided bad `p2-4` free-fall mapping (`n03` left `Unmapped`).
- **Biology evidence audit:** `.audit/phase5e2/biology_evidence_ledger.json` (`0600`): `5,000` Bio items across `25` families, **`0` independently verified claim-level citations, `0` recovered, `5,000` remain quarantined** (zero circular AI evidence).
- **Controlled personal `db.sqlite3` Pending import:** Pre-5E.2 backup `backups/pre-5e2-20261228-230649-IST/db.sqlite3` (`0600`, `54/54` row-by-row parity) → disposable restore rehearsal (2 passes, idempotent) → live import (`56` gap mini-lessons, `+338` `1-alias2/256` embeddings while preserving `170` legacy `1/256` vectors, `56` gap Guided Qs, `2,975` Orbit 10K `map-2` Guided Qs, `36` brand-new diverse original Pending Qs). Post-import: `47/54` tables exact SHA-256 unchanged, `7/54` append-only tables `0` PK mismatches, `PRAGMA integrity_check = ok`, `0` FK errors, mode `0600`.
- **Live personal DB totals (`8,216,576` B, SHA-256 `8574a93dbb18ed1c313581282e63abf7ed5d522e2c387b873d8d292cbd421e5e`):** `32` migrations, `54` tables, **`3,660` Qs** (`24` Demo untouched + `3,636` Pending [`605` authored non-stub + `56` preserved stubs + `2,975` 10K Guided] + **`0` Approved**), **`722` distinct Pending families**, **`114` Pending docs**, **`338` chunks**, **`508` local embeddings**, **`120` formulas** (`+30`), **`92` misconceptions** (`+27`).
- **Staff `/qi/` live summary fix:** Updated `intelligence/qi_views.py` to prefer `.audit/phase5e2/reports/summary.json` (fallback to `phase5e1`).
- **Verification:** Ruff `3/3` clean, `check` & `makemigrations --check --dry-run` clean, SQLite **`117/117`** (`3.419 s`), PostgreSQL 17.12 **`118/118`** (`5.618 s`, stopped cleanly). Zero external AI calls, ₹0 spend, Supabase untouched, no commits/pushes, no Phase 5F. See [PHASE_5E2_HANDOFF.md](PHASE_5E2_HANDOFF.md).

## Phase 5E.3 · Comprehensive Academic Expansion & Review Readiness · 28 December 2026

- **Complete Pending syllabus draft coverage (`265/265`):** Authored & ingested all **`154`** remaining EN+Hinglish Pending lesson docs (`60` P, `56` C, `38` B). Live [ACADEMIC_COVERAGE.csv](ACADEMIC_COVERAGE.csv): **`265` `substantive_draft_doc_and_authored_q`**, `0` partial, `0` stub-only, `0` uncovered, **`0` Approved**.
- **Orbit 10K `orbit10k-map-3` + Biology audit:** Promoted `orb10-n29 → p17-2` (`High: 477`, `Medium: 93`, `Unmapped: 8`, `Ambiguous: 2`), recovering **`+50` Physics Qs** (`3,025` cumulative eligible P/C Guided; **`6,975` quarantined**). Documented `7` canonical KG gap candidates (`canonical_concept_candidates.json`) and all **`250` distinct Biology claims across `25` families** (`0` verified citations, `0` recovered, `5,000` quarantined).
- **Content & visual assets:** Formulas **`120 → 141` (`+21`)**, misconceptions **`92 → 119` (`+27`)**, acyclic candidate prerequisite edges **`14 → 32` (`+18`)**, **`10` original accessible XML-valid SVG diagrams** (`.audit/content-staging/diagrams/`, `0700`/`0600`), and **`+36` diverse original Pending families** (`12` P, `12` C, `12` B).
- **Controlled personal `db.sqlite3` import (`11,186,176` B, SHA-256 `805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`):** `backups/pre-5e3-20261228-232100-IST/db.sqlite3` (`54/54` parity) → 2-pass rehearsal → live import + idempotency (`0/0/0/0` repeat) → `48/54` tables exact SHA-256 unchanged, `6/54` append-only `0` PK mismatches, `integrity=ok`, `0` FK errors. Totals: **`3,746` Qs** (`24` Demo, `3,722` Pending, `0` Approved), **`759` Pending families**, **`268` Pending docs**, **`1,416` chunks**, **`1,586` embeddings** (`1,416` `1-alias2/256` + `170` legacy `1/256`).
- **Staff `/qi/` cumulative summary fix:** `qi_views.py` prefers `phase5e3/reports/cumulative_summary.json` (showing `3,025` eligible / `6,975` quarantined without confusing already-imported rows as rejected).
- **Retrieval & verification:** `1,416`-chunk pure feature-hash eval: `14/20 (70.0%)` Top-1, `19/20 (95.0%)` Top-5, `1/2` off-topic (`<0.30`), `24.27 ms` avg. Ruff `3/3`, `check` & drift clean, SQLite **`117/117`** (`4.023 s`), PG 17.12 **`118/118`** (`7.087 s`, stopped). `ORBIT_AI_MODE=off`, ₹0, Supabase untouched, no commits/Phase 5F. See [PHASE_5E3_HANDOFF.md](PHASE_5E3_HANDOFF.md).

## Phase 5E.4 · Hybrid RAG, Query Understanding & Review Readiness · 29 December 2026

- **Critical bugs fixed:** Removed silent `[:512]` chunk truncation in `intelligence/retrieval.py` (`→ 4096`) and silent `[:100]` doc truncation in `intelligence/documents.py::scope_docs()` (`→ 1000`); restarted stale `--noreload` local server (`task-1142`, `/historical/` fixed `404 → 302/403/200`, `/qi/` shows `3,025` eligible / `6,975` quarantined).
- **Hybrid RAG implemented (zero heavy ML deps):** Added `intelligence/query_understanding.py` (EN/Hindi/Hinglish aliases, protected symbols, intent routing, distance-1 typo expansion) + BM25 (`k1=1.5, b=0.75`, 2× title/heading weight) + formula boost + RRF + scale-aware off-topic gate + `retrieve_detailed()` provenance. Wired into `mentor.py` and `academic_tools.py`.
- **105-query benchmark (`268` docs / `1,416` chunks):** Adopted weighted **`hybrid`** — **`97.8%` Top-1 (`97.8%` held-out)**, **`98.9%` Top-5**, **`0.983` MRR**, **Bio `100.0%`**, **Hinglish `85.7%`**, **off-topic `9/10`**, **injection `5/5`**, **permission leakage `0`**, **`1.73 MB` peak Python**. Evaluated `multilingual-e5-small` (MIT, ~118M params) — deferred (zero-dep hybrid already exceeds `90%` target).
- **Quality audit & P0 packets:** Verified `orb10-n29` genuinely tests `p17-2` threshold frequency; audited `154` lessons (`0` structural issues) & `10` SVGs (`0` accessibility/XML issues, schematic caveat noted); built `.audit/phase5e4/reviewer_packets/{ohm,mole,cell}.json` (`0600`); rehearsed version-aware `2-alias2/128` batched reindex & rollback (`0.221 s`).
- **Docs & contract:** Added [PHASE_5E4_HANDOFF.md](PHASE_5E4_HANDOFF.md), [HYBRID_RAG_ARCHITECTURE.md](HYBRID_RAG_ARCHITECTURE.md), [RETRIEVAL_BENCHMARK_5E4.md](RETRIEVAL_BENCHMARK_5E4.md), [PHASE_5F_INTEGRATION_CONTRACT.md](PHASE_5F_INTEGRATION_CONTRACT.md). Personal `db.sqlite3` byte-identical (`SHA-256 805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`), Supabase untouched, `ORBIT_AI_MODE=off`, ₹0 spend, `0` approved.

## Phase 5F · Unified Orbit AI Brain (Offline Orchestration) · 29 December 2026

- **Zero-migration orchestration implemented:** Added [brain_intents.py](../intelligence/brain_intents.py) (`27` intents, EN/Hindi/Hinglish, multi-intent), [brain_tools.py](../intelligence/brain_tools.py) (`19` allowlisted typed tools, `MAX_TOOLS_PER_TURN = 6`), [brain_decisions.py](../intelligence/brain_decisions.py) (unified read-only profile, `9` paths A–I, state-fingerprinted idempotent study plan proposals), [brain.py](../intelligence/brain.py) (`ask_brain()` + privacy-first `route_provider()`), and `/brain/` + `/brain/confirm/` linked from `/mentor/`.
- **Retrieval reliability & scale:** Fixed `\b` word boundary in `SYMBOL_RE` (killed false `ea` hit in `"league"`), added `OFF_TOPIC_DOMAIN_RE`, mapped `"current aur voltage"` → `ohm`, added `truncated` metadata. Pure-Python BM25 scale: `1,416` chunks (`14.19 ms` / `2.85 MB`), `5,000` (`48.44 ms` / `10.14 MB`), `10,000` (`96.84 ms` / `20.20 MB`).
- **Verification:** Ruff clean, `check` & drift clean (`0` new migrations), SQLite **`129/129`** (`8.566 s`), PG 17.12 **`130/130`** (stopped cleanly), personal `db.sqlite3` byte-identical (`805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`), Supabase untouched, `ORBIT_AI_MODE=off`, **INR 0**, **`0` Approved**. See [PHASE_5F_HANDOFF.md](PHASE_5F_HANDOFF.md).

## Phase 5G · Personalized AI Teacher & Real Plan Application · 29 December 2026

- **Real atomic study plan application:** Upgraded `confirm_plan_proposal()` in [brain_decisions.py](../intelligence/brain_decisions.py) to atomically upsert canonical `DailyAvailability` (`15–720 min`) and save a new `StudyPlan` generation via `study.planner.build()`, preserving completed `PlannedWork`, enforcing stale rejection & idempotency (`mutated_mastery=False`).
- **16 teacher modes, 4 depth levels & SVG safety:** Extended [brain.py](../intelligence/brain.py) (reusing existing `mentor_modes.MODES`) with `TEACHER_MODES`, `DEPTH_LEVELS`, `recommend_depth()`, and `TEACHER_LANGUAGES`; added strict pure-Python [svg_safety.py](../intelligence/svg_safety.py) (`10/10` staged SVGs pass, `6/6` XSS/XXE payloads blocked); upgraded responsive `/brain/` UI linked seamlessly into `/mentor/`.
- **Verification:** Ruff clean, `check` & drift clean (`0` new migrations), SQLite **`134/134`** (`8.569 s`), PG 17.12 **`135/135`** (`13.282 s`, stopped cleanly), personal `db.sqlite3` byte-identical (`805a0b8ef4a1ea4059f27a18e929623f1069378e1734eb591425a6ebeec20a1f`), Supabase untouched, `ORBIT_AI_MODE=off`, **INR 0**, **`0` Approved**. See [PHASE_5G_HANDOFF.md](PHASE_5G_HANDOFF.md).

## Phase 6 · Premium UI/UX Redesign & Responsive Student Platform · 29 December 2026

- **Design system & shell:** Rebuilt [study.css](../study/static/study.css) (Midnight `#0B1120` dark + crisp Light `#F4F7FA`, teal `#2DD4BF`/`#0F766E`, indigo `#818CF8`/`#4338CA`, zero external fonts/frameworks), added [orbit-ui.js](../study/static/orbit-ui.js) (`<2 KB`, theme toggle, mobile drawer, password show/hide, zero `innerHTML`), redesigned [base.html](../study/templates/base.html) (sidebar + mobile bottom nav + anti-FOUC + inline SVG favicon fixing mobile `404`), [form.html](../study/templates/form.html), [home.html](../study/templates/home.html), and [brain.html](../intelligence/templates/brain.html).
- **Visual & responsive acceptance:** **`60/60`** real Chrome checks (`5` viewports × `12` pages): `0` issues, `0` overflows, `0` console errors, `0` broken assets; visually inspected `10` rendered screenshots (`.audit/phase6/screenshots/`). Verified **Journey E** explicitly (`turns=2`, `idempotent_retry=True`, `attempts_created=0`).
- **Verification & Phase 7 prep:** `5/5` JS checks clean, `check` & drift clean (`0` migrations), SQLite **`134/134`** (`9.677 s`), PG 17.12 **`135/135`** (`13.783 s`, stopped), personal DB & Supabase untouched, **INR 0**, **`0` Approved**. Added [PHASE_6_HANDOFF.md](PHASE_6_HANDOFF.md) & [PHASE_7_DEPLOYMENT_CONTRACT.md](PHASE_7_DEPLOYMENT_CONTRACT.md).
