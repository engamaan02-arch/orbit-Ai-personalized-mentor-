# Live Supabase Administrator Bootstrap & Pre-Launch Runtime Grant Fix

**Date:** 29 December 2026 (IST)  
**Target:** Existing Supabase PostgreSQL `17.12` (`orbit` schema)

## 1. Current Verified State (Read-Only)
- Existing staff / superuser accounts in `orbit.auth_user`: **`0`** (all 3 existing accounts have `is_staff=False`).
- Existing auth groups in `orbit.auth_group`: **`0`** (`[]`).
- `config/supabase_settings.py` **intentionally blocks `createsuperuser`** — use **`setup_academic_staff`** instead!

## 2. Secure Interactive Admin Bootstrap Procedure (No Hardcoded Passwords!)
Existing command: [`study/management/commands/setup_academic_staff.py`](../study/management/commands/setup_academic_staff.py)
- Uses `getpass.getpass()` (never passes passwords via CLI args, env vars, logs, or chat).
- Validates password via Django `AUTH_PASSWORD_VALIDATORS`.
- **Explicitly refuses** to elevate any existing non-staff student account (`Refusing to elevate existing non-staff account`).
- Configures least-privilege `content_uploader` (`11` perms) and `academic_reviewer` (`7` perms) groups automatically (strict uploader ≠ reviewer separation).

Run locally from a clean shell with `ORBIT_PROFILE=migrator` (never on Render runtime!):
```bash
ORBIT_PROFILE=migrator DJANGO_SETTINGS_MODULE=config.supabase_settings \
  .venv/bin/python manage.py setup_academic_staff --role admin --username orbit_owner
```
*(Optional separate academic review accounts later: `--role uploader --username orbit_uploader` and `--role reviewer --username orbit_reviewer`.)*

Verify afterward (read-only): `orbit.auth_user` has `1` active staff/superuser (`orbit_owner`), and zero student accounts were elevated.

## 3. Critical Pre-Launch Runtime Grant Finding (`auth_user`)
Read-only audit of `information_schema.role_column_grants` on live Supabase found:
- `orbit_runtime` currently has **`SELECT`** on `auth_user` + **`UPDATE (last_login)`** only.
- It **lacks `INSERT`** (needed for invite-only registration) and **`UPDATE (password)`** (needed for password reset / change password).
- **Least-privilege SQL to approve & run as `orbit_migrator` BEFORE launching Render:**
```sql
GRANT INSERT ON orbit.auth_user TO orbit_runtime;
GRANT UPDATE (password, last_login) ON orbit.auth_user TO orbit_runtime;
GRANT USAGE, SELECT ON SEQUENCE orbit.auth_user_id_seq TO orbit_runtime;
```
- **Security guarantee:** `orbit_runtime` receives **NO** `UPDATE` on `is_staff`, `is_superuser`, `is_active`, or `username`, and **NO** `DELETE` on `auth_user` — preventing student privilege escalation at the PostgreSQL database layer!

## 4. Applied & Verified Status (29 Dec 2026)
- Minimal `orbit.auth_user` grants applied via `orbit_migrator`: **`{INSERT, SELECT}`**, **`UPDATE (last_login, password)`**, **`auth_user_id_seq` `USAGE, SELECT`**.
- Full rollback-only `orbit_runtime` lifecycle PASSED: invite → register → verify email → login (`last_login`) → password reset (`password`) → re-login (old password rejected) → rollback clean (`auth_user: 3 → 3`).
- PostgreSQL-level escalation denials PASSED: `is_staff`, `is_superuser`, `is_active`, and `DELETE` → all `ProgrammingError`.
- Production offline AI (`ORBIT_ENV=production`, `ORBIT_AI_MODE=offline`, `ORBIT_AI_STOP=0`) PASSED: `enabled()=True`, `embedding_model=offline/feature-hash/1-alias2/256`, `acceptance_routes=()`, `Groq`/`Gemini` both **`unapproved`**, `search_academic_content`/`search_formulas` active (NOT `disabled`; `insufficient` in `Demo` only because Demo has 0 approved docs), `ask_brain` → `ok` (`134` chars).
- Admin account (`setup_academic_staff --role admin --username orbit_owner`) remains ready for the owner to run interactively (no password ever stored in chat/code/logs).

## 5. Final Tightened Runtime Grants (Two-Student Closed Pilot, 29 Dec 2026)
- Because `ORBIT_REGISTRATION_MODE=disabled` and all accounts are created via `orbit_migrator` (`create_student` / `setup_academic_staff`), **`INSERT` on `orbit.auth_user` and `USAGE, SELECT` on `orbit.auth_user_id_seq` were REVOKED from `orbit_runtime`**.
- **Final verified `orbit_runtime` privileges on `orbit.auth_user`:**
  - Table: **`{SELECT}`** only
  - Column `UPDATE`: **`['last_login', 'password']`** only
  - Sequence `auth_user_id_seq`: **`(False, False)`**
- **All 6 PostgreSQL-level attack probes DENIED (`ProgrammingError`):** `insert_student`, `insert_superuser`, `update_is_staff`, `update_is_superuser`, `update_is_active`, `delete_user`.
- **Core flows verified (rollback-only):** `last_login` update, `password` update, `StudentOnboarding` read/write, `Question` read (`11,494` Pending/stub), `Attempt` read, `StudyPlan` read. Existing `auth_user` count unchanged (`3`).
