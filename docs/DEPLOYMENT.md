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
