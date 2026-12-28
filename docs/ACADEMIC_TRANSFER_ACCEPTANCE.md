# Phase 7A — Academic-Only PostgreSQL Transfer Acceptance

**Date:** 29 December 2026  
**Tooling:** `intelligence/academic_transfer.py` + `manage.py transfer_academic_pack {export,import}`  
**Live Supabase:** **UNTOUCHED** (rehearsed strictly on disposable local PostgreSQL `17.12` lab)

## 1. Export Pack Verification (`.audit/phase7a/academic_transfer_pack.json`)

- **Size:** `21,820,071` bytes (`20.81 MB`), mode `0600`
- **SHA-256:** `1e80fe9b747791791af6f0b494ef725ba5d64e530dc64e1b9100d9e9e1fc8a32`
- **Zero PII verified:** `23` personal/session/student tables excluded (`auth_user`, `django_session`, `study_profile`, `study_attempt`, `study_mistake`, `study_studyplan`, `study_coaching*`, `intelligence_mentor*`, `intelligence_usage`); zero password hashes, emails, or real usernames in payload.
- **Document uploader FK:** Assigned on target strictly to inactive, unusable-password placeholder `orbit_academic_transfer` (`is_active=False`, `is_staff=False`).

## 2. Disposable PostgreSQL 17.12 Full Rehearsal

| Metric | Value |
|---|---|
| Target DB size BEFORE | `33,289,907` bytes (`31.75 MB`) |
| Target DB size AFTER | `50,501,299` bytes (`48.16 MB`) |
| **Net academic footprint delta** | **`+17,211,392` bytes (`+16.41 MB`)** |
| First transactional import time | **`4,132.5 ms` (`4.13 s`)** |
| Repeat idempotent replay time | **`1,839.8 ms` (`1.84 s`)** |
| Duplicate rows inserted on replay | **`0` questions · `0` chunks · `0` embeddings** |
| Verified transferred counts | `15` sources · `1` syllabus version · `265` concepts · `467` nodes · `14` edges · `59` batches · **`11,247` Qs (`0` Approved, `11,223` Pending, `24` Demo)** · **`3,332` secondary links** · `268` docs · `1,416` chunks · `1,416` active `alias2` embeddings |

## 3. Two Real Bugs Caught & Fixed During Rehearsal

1. **Topological `SyllabusNode` ordering:** `SyllabusNode.full_clean()` rejects non-Subject roots. Fixed by sorting nodes top-down (`Subject → Unit → Chapter → Topic → Concept`) during upsert.
2. **Non-null `Document.uploader_id`:** Fixed by provisioning inactive unusable-password system placeholder `orbit_academic_transfer` strictly on target DB (zero personal user export).

## 4. Rollback Procedure (For Future Authorized Cloud Transfer)

1. Take verified logical backup of Supabase dev before running `transfer_academic_pack import --allow-target`.
2. Verify checksum & dry-run locally first; transfer runs inside a single `transaction.atomic()` block (any failure rolls back cleanly).
3. Keep `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, Data API OFF, and grant `orbit_runtime` minimal DML only.
