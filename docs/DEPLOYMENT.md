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
