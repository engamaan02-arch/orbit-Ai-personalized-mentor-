# Local only
Use loopback and keep debug private. No public hosting. Before hosting add production settings, HTTPS, secure cookies, trusted hosts, managed secrets, PostgreSQL, static serving, rate limits, encrypted backup rotation and tested rollback.

## Existing workspace upgrade to study 0005_content
Use only after explicit authorization. Phase 3A implementation did not run this on the personal database. Review the migration plan first with `python manage.py migrate --plan`. Rehearse in a disposable copy before upgrading valuable data.
Finish active quizzes first if still running the old code. Stop all writers and development servers. In a new terminal at the project root, run the following. The subshell stops on error and migrates only after checking the backup. Do not seed the personal database.

```sh
source .venv/bin/activate
(
  set -eu
  umask 077
  test -s db.sqlite3
  mkdir -p backups
  folder=$(mktemp -d backups/pre-content.XXXXXXXX)
  backup="$folder/db.sqlite3"
  sqlite3 -readonly db.sqlite3 ".backup $backup"
  echo "$backup"
  test "$(sqlite3 -readonly "$backup" 'PRAGMA integrity_check;')" = ok
  sqlite3 -readonly "$backup" 'SELECT count(*) FROM study_question; SELECT count(*) FROM study_attempt; SELECT count(*) FROM study_mistake;'
  python manage.py migrate --plan
  python manage.py migrate study 0005_content
  python manage.py showmigrations study
  sqlite3 -readonly db.sqlite3 'PRAGMA integrity_check; SELECT count(*) FROM study_question; SELECT count(*) FROM study_attempt; SELECT count(*) FROM study_mistake;'
)
```

Verify integrity is ok, all counts match and study 0001 through 0005 are checked. Start with `python manage.py runserver 127.0.0.1:8000`. Keep the backup private.

The snapshot migrations are forward-only. For recovery stop writers, preserve the failed database and sidecars separately, copy the backup to a clean directory with matching pre-upgrade code and verify integrity and counts there before switching. Keep the original backup. Rotate sessions after restoring.

## Upgrade from 0005_content to 0006_knowledge_graph

The earlier 0005 checkpoint is historical. Use matching code and a reviewed migration target for each upgrade. The personal 0006 upgrade requires separate explicit authorization. Stop writers, confirm configured SQLite path and migration history, and inspect the plan for only study 0006. Use a new private timestamped backup with Python sqlite3.Connection.backup or the SQLite .backup command. Verify integrity and foreign keys. Restore it via the backup API into a different disposable file and compare all old rows. Point an isolated Django settings module at that restored file and verify its resolved path. Rehearse `python manage.py migrate study 0006_knowledge_graph` there. Check all historical columns, keys, users, answers, notes, availability and correction ledger. Stop for any unexpected change.

Only after successful rehearsal and confirming the original still matches the backup, use the same targeted command with the original settings, verify again and check showmigrations. No reseeding. Syllabus data is a separate draft import. Follow [the import guide](SYLLABUS_IMPORT_GUIDE.md) with approved inputs. Keep backups outside source control.

## Historical Phase 3C procedure from 0006 to 0007

This historical procedure covered 0007 alone. Use the 3C.1 target below for current code. Do not use a preview as a replacement for personal data.

1. Stop writers and verify the configured SQLite path, installed migrations and `python manage.py migrate study 0007_diagnostics --plan`. Inspect the exact migration. Expect only 0007. Stop on unexpected operations.
2. Create a new private timestamped backup with SQLite's backup API. Verify integrity and foreign keys. Restore via the API to a separate empty path. Compare every original column, identity, relationship and grade. Keep the original and its backup untouched.
3. Point isolated settings at the restored file. Assert the actual connection path before `python manage.py migrate study 0007_diagnostics`. Verify the result, migration ledger, integrity and foreign keys. Compare all pre-existing values including graph history, profile, availability, mocks, questions, display order, attempts, mistakes and corrections. Django may add content types and twelve default permissions for the three new models. No existing permission may disappear.
4. Stop on any unexplained difference. Only after authorization and successful rehearsal run the identical reviewed target on the personal database, repeat comparisons and run the isolated acceptance suite. Do not seed or import candidates. Retain the verified backup and previous matching code for recovery.

## Phase 3C.1 · verified 27 December 2026

Personal and preview now require study.0008_paused_attempt. For a separately authorized 0006 upgrade follow the safeguards above with `python manage.py migrate study 0008_paused_attempt --plan` and target `python manage.py migrate study 0008_paused_attempt` on the restore first. Expect only 0007 then 0008. From 0007 expect only 0008. Verify parked flags match unfinished paused diagnostic items, family uniqueness and one unparked unfinished attempt per owner. Compare every prior value and check SQLite integrity and foreign keys before and after. Retain the private pre-3C.1 backup with matching 0006 code for recovery. The data migration is forward only.

## Phase 3D.1 · verified 27 December 2026

The authorized 0008 to 0009 personal upgrade passed. The private pre-3d1-20261227-003124-IST backup and independent restore matched. All 30 previous tables passed the historical comparison. No pending operations. The procedure below applies to older installations only with separate authorization.

After explicit authorization stop all writers, confirm the resolved personal path and the 0008 ledger, and inspect `python manage.py migrate study 0009_learning_history --plan`. Expect only 0009. Create a new private timestamped SQLite API backup and restore to another empty path. Compare all original fields, relationships and keys and verify integrity and foreign keys on all copies. Assert the isolated settings path before rehearsing `python manage.py migrate study 0009_learning_history` on the restored copy. Expect two new models, one empty JSON context per existing attempt, two content types, eight default permissions and one migration record. Preserve all old rows including policy, session, item, paused attempts, grades and snapshot fields. Check for pending migrations. Stop on any discrepancy.

Compare the untouched original with the backup again. Only after successful rehearsal and authorization apply the same reviewed command to the personal database. Repeat all checks, isolated tests and local route acceptance. Do not seed or import. Keep the backup with matching 0008 code. For rollback preserve failed files separately, restore the verified backup into a clean location under matching code and verify before switching.

## Phase 4A · isolated release and Phase 4A.1 upgrade

Phase 4A.1 upgraded personal SQLite from 0009_learning_history to 0010_adaptive_planner. The procedure below remains relevant to older installations. Never use the fresh-install seed path on existing data.

Local demo preview on 127.0.0.1 port 8004 uses the ignored .audit/planner_preview.py settings with .audit/planner-preview.sqlite3 and separate cookie names. Its source was the existing 0009 demo preview. The SQLite backup API created a new copy, only 0010 was applied there and all historical study and auth rows matched. No personal data was copied. For this local setup only, verify the settings path first and run `env PYTHONPATH=.audit:. DJANGO_SETTINGS_MODULE=planner_preview .venv/bin/python manage.py runserver 127.0.0.1:8004 --noreload`.

After separate authorization for 4A.1, stop writers and resolve the actual personal path. Verify the 0009 ledger and inspect `python manage.py migrate study 0010_adaptive_planner --plan`. Expect four CreateModel operations only. Create a private timestamped SQLite API backup. Check integrity and foreign keys, restore via the API to a different disposable path and compare all rows. Verify the restored settings path before rehearsing the exact reviewed target. Compare every previous row, primary key and relationship including users, review status, diagnostic snapshots, question versions, evidence, retests, mistakes and grade changes. Expect only the four empty tables, migration ledger entry, four content types and 16 standard permissions. Stop on any discrepancy. After successful rehearsal and rechecking the unchanged original, apply the same reviewed target to the authorized personal path. Repeat comparisons, integrity, foreign keys, migration checks and authenticated route checks before restarting. Never reset, reseed or import preview content.

Local HTTP retains deployment warnings W004, W008, W012, W016 and W018. Production would require a private production key, restricted hosts, HTTPS, suitable HSTS, secure cookies, DEBUG off and hardened serving. No public deployment is authorized.

### Phase 4A.1 verified upgrade · 27 December 2026

Stopped personal 8000 and isolated planner 8004. Confirmed database handles released. SQLite API backup in private backups/pre-4a1-20261227-025948-IST/db.sqlite3 and independent restore matched the original. Only study.0010_adaptive_planner was pending. Rehearsal and personal application preserved all earlier fields and keys across 32 tables, with four empty planner tables, four content types, 16 permissions and one migration entry added. Integrity OK, no foreign key violations or outstanding migrations. Both loopback servers restarted with separate databases. No content imports or permission assignments.

## Phase 4B and controlled 4B.1 upgrade

Personal db.sqlite3 reached study.0011_coaching in Phase 4B.1. The local 8005 preview uses ignored .audit/coaching_preview.py with separate cookies and a restored demo copy. Start locally with `env PYTHONPATH=.audit:. DJANGO_SETTINGS_MODULE=coaching_preview .venv/bin/python manage.py runserver 127.0.0.1:8005 --noreload` only after confirming the isolated path.

For older installations get separate authorization, identify the personal database, stop writers and check the 0010 ledger and complete migration plan. Expect only 0011_coaching. Make a private timestamped SQLite API backup, run integrity and foreign-key checks, restore to a separate disposable path and compare all historical rows. Verify the resolved settings path before rehearsing the reviewed target. Expect three empty tables, two uniqueness constraints, two composite indexes, three content types, 13 permissions and one ledger addition. Compare all original fields and relationships, including plan snapshots and activity. Stop on discrepancies. After successful rehearsal recheck the unchanged original and apply only the reviewed target. Repeat comparisons, integrity, foreign keys, drift, system and authenticated route checks before restart. Do not seed, reset or copy preview content.

### 4B.1 acceptance · 27 December 2026

Stopped 8000 and 8005, confirmed no open database handle and made a private SQLite API backup at backups/pre-4b1-20261227-032332-IST/db.sqlite3. Independent restoration and rehearsal of only 0011 passed. Rechecked original equality before application. All old fields and keys across 36 tables matched, three empty tables and expected permissions, content types and ledger entry added. Integrity OK, foreign keys clean, no migrations pending. Both loopback servers restarted. Personal student views returned 200 in a rollback-only transaction. No enrollment was created.

## Phase 4C · local lab only

The historical SQLite commands above must only be used in a verified local environment with separate upgrade authorization. This milestone requires no personal migration. Keep SQLite authoritative and use clean process environments when switching backends. [Lab instructions](POSTGRESQL_SETUP.md), [database boundaries](DATABASE_SECURITY.md), [recovery](CLOUD_DATABASE_MIGRATION_PLAN.md) and [manual hosted checkpoint](SUPABASE_SETUP.md) govern future work.

Local check --deploy still reports W004 HSTS, W008 HTTPS redirect, W012 secure session cookies, W016 secure CSRF cookies and W018 DEBUG. These warnings apply to loopback development. Hosted settings disable debug and require a distinct signing key and secure cookies. Production still needs an HTTPS endpoint, trusted proxy and host configuration, CSRF review, staged HSTS, static delivery, rate limiting, least-privilege verification, monitoring and tested recovery. No deployment or hosted connection occurred.

## Phase 4C.1 synthetic development boundary

The verified hosted configuration is opt-in. Use the [existing project procedure](SUPABASE_SETUP.md) and restricted runtime identity. Do not expose this debug environment publicly. Secure cookies require HTTPS for actual hosted browser sessions. Chrome regression used isolated loopback servers. Database workloads measured via the Ireland pooler are separate from browser results. No personal cutover, production deployment or AI access has been authorized.

## Phase 5A · historical pre-upgrade state

Keep ORBIT_AI_MODE=off on personal and hosted environments. The lab does not query its own tables when disabled. The additive intelligence migration has only been rehearsed on disposable databases. Do not migrate either persistent target automatically. Use the [controlled 5A.1 procedure](PHASE_5A_HANDOFF.md), verify backup, restore, history and runtime grants, and explicitly authorize each target. No hosted role, Data API setting, extension, bucket or provider credentials changed. Keep the local .env.ai file ignored and private. See [provider setup](AI_PROVIDER_SETUP.md). Production release and existing deployment hardening remain separate.

## Phase 5A.1 · completed controlled upgrade

Personal SQLite and the synthetic hosted development schema are both migrated. No pending migrations. Keep ORBIT_AI_MODE=off by default. The previous upgrade instructions are history. Personal backup backups/pre-5a1-20261227-192813-IST/db.sqlite3 has private before and accepted manifests. Stop local writers, preserve current files, use SQLite backup API to a fresh path and compare integrity, foreign keys and manifests before any separately authorized switch. Never overwrite newer work with a pre-upgrade copy.

The hosted 44-row auth and study logical fixture and 39-table pre-upgrade fingerprints are protected under .audit/phase5a1/cloud-20261227-193419. The fixture was independently restored to an empty old schema before forward migration. This is an application-only recovery aid. It excludes full physical backup, roles, grants and managed state. Reconstruct the migration ledger through Django, verify fixture parity on an isolated database, then recheck grants, extensions, sequences and owners. Never load a fixture over the hosted target. Stop on ambiguous migration outcomes, inspect the ledger and permissions before retrying. Keep AI disabled on failure. The original loopback server was restarted at 127.0.0.1:8000. No public deployment.

## Phase 5B.6 · `intelligence.0002_mentor` upgrade completed (28 December 2026)

Both personal `db.sqlite3` and Supabase dev (`orbit` schema) are now at **31 migrations** (`study.0011_coaching`, `intelligence.0001_foundation`, `intelligence.0002_mentor`, **51 tables**). Keep `ORBIT_AI_MODE=off` and `ORBIT_AI_STOP=1`. Personal backup: `backups/pre-5b6-20261228-011910-IST/db.sqlite3` (mode `0600`). Cloud synthetic backup: `.audit/phase5b6/cloud-20261228-012218-IST/` (mode `0600`). See [PHASE_5B6_MIGRATION_ACCEPTANCE.md](PHASE_5B6_MIGRATION_ACCEPTANCE.md) for verification and recovery details. Local loopback server runs at `http://127.0.0.1:8000/`. No public deployment.

**Phase 5C.1 upgrade completed (28 December 2026):** Both personal `db.sqlite3` (`0600`) and Supabase dev (`orbit` schema) are now at **32 migrations / 54 tables** (`study.0011_coaching`, `intelligence.0001_foundation`, `intelligence.0002_mentor`, `intelligence.0003_question_intelligence`). Personal backup: `backups/pre-5c1-20261228-013843-IST/db.sqlite3` (`0600`). Cloud synthetic backup: `.audit/phase5c1/cloud-20261228-013857-IST/` (`0600`). Keep `ORBIT_AI_MODE=off` and `ORBIT_AI_STOP=1`. Local loopback server runs at `http://127.0.0.1:8000/`. See [PHASE_5C1_MIGRATION_ACCEPTANCE.md](PHASE_5C1_MIGRATION_ACCEPTANCE.md).
