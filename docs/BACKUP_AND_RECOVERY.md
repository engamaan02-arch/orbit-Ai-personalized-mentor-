# Backup and Recovery Procedure

## Local Personal SQLite Backups (Verified `0600`)
- `backups/pre-485-20261229-202315-IST/db.sqlite3`
- `backups/pre-486-20261229-204440-IST/db.sqlite3`
- `backups/pre-487-20261229-213426-IST/db.sqlite3`
- Current live `db.sqlite3`: mode `0600`, `35` migrations (`study.0014_student_journey_v2`), `integrity_check: ok`, SHA-256 `6af92a6e09879f1047ac0acb51ff2300c504e8fe67531c7ed91b83e9d6f52218`.
- Zero-PII academic pack: `.audit/phase50/academic_pack.json` (`21 MB`, `0600`, SHA-256 `f638426ffceb35146ef520238622961438c0e7db2930d46b3e2fc70102ec2cb7`).

## Recovery Rules
1. **Before any live Supabase DDL/import:** Take a fresh Supabase dashboard backup or logical `pg_dump` of schema `orbit` into an owner-only `0600` local file outside Git.
2. **SQLite restore:** Stop app server → copy backup to a temp path → verify `PRAGMA integrity_check;` and `PRAGMA foreign_key_check;` → swap atomically with `chmod 0600`.
3. **Academic content rebuild:** Because `transfer_academic_pack import` is checksum-verified and idempotent, all `11,518` questions, `265` concepts, `268` docs, and `1,416` chunks/embeddings can be rebuilt into a clean PG `17.12` database in seconds (Pass 2 = `0` duplicates).
4. **Never commit** `.sqlite3`, `.dump`, `.sql`, `.audit/`, or `backups/` to Git.
