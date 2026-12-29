# Phase 48.1 — Authentication Migration Acceptance

**Date:** 29 December 2026  
**Migration:** `study.0012_journey_auth` (`6` additive models)

## Backup, Rehearsal & Upgrade Evidence
- **Backup path:** `backups/pre-481-20261229-034713-IST/db.sqlite3` (`24,289,280` B, mode `0600`)
- **Pre-upgrade SHA-256:** `bcea491ad332138e238e08c9b97912cfaa2dda054d10dc3508bbeee43dd1d369`
- **Rehearsal copy:** `.audit/phase48/rehearsal.sqlite3` — `51/51` pre-existing data tables matched identically; `integrity_check: ok`, `fk_check: []`.
- **Personal DB post-upgrade:**
  - **SHA-256:** `7dea5c49373dceb3d76b4aecdba184586ab11516a168f4884a0c8c7f1b099446` (`24,395,776` B, mode `0600`)
  - **Migrations:** `32 → 33` (zero pending)
  - **Tables:** `54 → 60` (`+6`: `study_accountsecurity`, `study_chapterconfidence`, `study_diagnosticblueprint`, `study_emailtoken`, `study_registrationinvite`, `study_studentonboarding`)
  - **Preserved data tables:** **`51/51`** exact row & SHA-256 match
  - **Expected metadata deltas:** `django_migrations 32→33`, `django_content_type 48→54`, `auth_permission 196→220`
  - **Legacy accounts intact:** `student`, `demo`, `orbit_uploader`, `orbit_reviewer` (`0` forced resets)

## Acceptance Matrix
- Private invite-only default (`ORBIT_REGISTRATION_MODE=invite_only`), SHA-256 invite codes, expiry & reuse blocking, zero role escalation.
- Normalized case-insensitive email uniqueness, email-first + legacy username login, Remember me (`14` days vs browser session), logout.
- Single-use SHA-256 email verification (`24h`) & password reset (`1h`) tokens, `60s` resend cooldown, generic safe forgot-password response.
- Topbar badge bug fix on `/invites/`: renamed context key `mode` → `reg_mode` so topbar always shows workspace (`Demo`), never `invite_only`.
- Production email delivery **not** configured (local `locmem`/`console` backend only, `INR 0`).
