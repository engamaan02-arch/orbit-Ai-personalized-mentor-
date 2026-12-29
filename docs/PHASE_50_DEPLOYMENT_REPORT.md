# Phase 50 — Production Deployment & Final Regression Acceptance Report

**Date:** 29 December 2026 (IST)  
**Repository:** `/Users/amaan/Developer/NEET-AI`  
**Target:** Private, invite-only Orbit NEET 2027 pilot (**INR 0** target infra & AI spend)

---

## Executive Summary

**Engineering, Regression & Cloud-Packaging Status: READY FOR OWNER APPROVAL & HOSTED DEPLOY.**  
**Live Online URL Status: `NOT ATTEMPTED` (Awaiting explicit owner approval for Supabase migration, GitHub push, Render dashboard creation, and Brevo/Resend HTTPS API key entry).**

### Verified Achievements in Phase 50
1. **Resolved BOTH pre-existing regression failures cleanly (zero authz removed!):**
   - `study/workspace_resolver.py`: Stopped dirtying `django_session` with default `"Demo"`/`"Preview"` on read-only GET requests (`SAVEPOINT + UPDATE + RELEASE` eliminated on every page load). Brought `/map/` down from `20 → 17` queries (`< 20`) and restored constant query growth (`35 == 35`).
   - `study/test_upgrade.py`: Updated forward-migration assertion from stale `0011_coaching` to full real chain `0011_coaching → 0012_journey_auth → 0013_private_preview → 0014_student_journey_v2`, asserting new tables exist cleanly with zero data loss.
2. **Full Dual-Backend Test Suites PASSED (`728 / 728` unique Django executions + `orbit10k_checks`):**
   - **SQLite (`364 / 364` OK, `34.409 s`)**, `0` failures, `0` errors, `0` skipped.
   - **PostgreSQL `17.12` (`364 / 364` OK, `46.923 s`)**, `0` failures, `0` errors, `0` skipped.
   - **PostgreSQL `17.12` `intelligence.orbit10k_checks` (`1 / 1` OK, `1.226 s`, `peak_rss: 142 MB`)**.
   - **JS syntax:** `4/4` (`confidence.js`, `math.js`, `orbit-ui.js`, `quiz.js`) `node --check` OK.
   - **Ruff check:** All touched modules pass with `0` errors.
   - **Static & Deploy Check:** `collectstatic --dry-run` (`203` files), `manage.py check --deploy` (`0` errors, only intentional `W021` `SECURE_HSTS_PRELOAD=0` for pilot subdomain).
3. **Caught & Resolved a Critical Cross-DB Migration Blocker BEFORE Touching Supabase:**
   - Audited every `UUIDField` across all `63` SQLite tables. Found **1 legacy non-hex token** (`study_importbatch.token` rowid `60` = `'phase484wavev1000000000000000001'`, `211` linked Phase 48.4 questions).
   - Fixed `intelligence/academic_transfer.py` with `.only("id", "digest", "count", "report")` & `.defer("batch__token")` so exports succeed **without mutating personal `db.sqlite3`**.
4. **Full Double-Pass Idempotent SQLite → PostgreSQL `17.12` Rehearsal PASSED:**
   - Exported zero-PII checksummed pack `.audit/phase50/academic_pack.json` (`21 MB`, `22,170,908` bytes, SHA-256 `f638426ffceb35146ef520238622961438c0e7db2930d46b3e2fc70102ec2cb7`).
   - Rehearsed on clean PG `17.12` (`35` migrations, `62` tables in `public`): `18` sources, `1` syllabus version, `265` concepts, `467` nodes, `14` dependencies, `11,518` questions (`11,494` Pending/stub, **`0` Approved**, `24` Demo), `3,332` secondary M2M links, `268` docs, `1,416` chunks, `1,416` embeddings, `8,328` Unicode stems, `0` null batch tokens, `q_seq=(11518, 11518)`, `1` inactive technical owner (`orbit_academic_transfer`).
   - Pass 2 idempotency (`1.9 s`): **`0` duplicate questions, `0` duplicate chunks, `0` duplicate embeddings**.
5. **Portable Non-Infringing Runtime Data Bundle (`intelligence/data/`):**
   - Copied 6 verified excerpt-free JSON files (`~1.0 MB` total; **0 raw PDFs, 0 copyrighted stems, 0 coaching answer keys, 0 student PII**) and added `intelligence/data_paths.py`. Cloud deploys no longer depend on git-ignored `.audit/`.
6. **Production Packaging & Free-Tier Trap Prevention:**
   - Verified official 2026 free-tier policies: **Render Free** (no credit card, 750 hr/mo, 15m sleep) **blocks outbound SMTP ports 25/465/587**. **Koyeb Free** requires a credit card ($29 pre-auth hold).
   - Built zero-dependency **`study/email_backends.py` (`HTTPSAPIEmailBackend`)** using Port 443 REST APIs (Brevo v3: `300/day` free; Resend: `100/day` free).
   - Added `requirements-production.txt`, `build.sh`, `start.sh`, `Procfile`, `render.yaml`, `.env.production.example`, and cookie/HSTS/healthz hardening in `config/settings.py`.
7. **Non-Destructive Read-Only Supabase Preflight Verified:**
   - Connected as `orbit_migrator` over verified TLS (`ssl=True`, `prod-ca-2021.crt`): PostgreSQL **`17.12`**, schema **`orbit`**, **`pgvector 0.8.2`**, **`32` migrations**, **`54` tables** (latest `study.0011_coaching`, `intelligence.0003_question_intelligence`), `24` questions, `3` concepts, `0` docs, `2` users.
   - `orbit_runtime` confirmed least-privilege (`permission denied for table django_migrations`).
   - **Personal `db.sqlite3` untouched:** `0600`, SHA-256 `6af92a6e09879f1047ac0acb51ff2300c504e8fe67531c7ed91b83e9d6f52218`.

## Explicit Owner Approvals Required Before Live Launch
1. Approve migrating Supabase `orbit` schema (`study.0011_coaching → 0014_student_journey_v2`, `32 → 35` migrations, `54 → 62/63` tables) and running idempotent `transfer_academic_pack import`.
2. Confirm whether Areeba starts with a **fresh invite-only pilot account** on the online URL (recommended — zero Demo contamination!) or whether anything legacy should be ported separately.
3. Push approved repo state to a **private GitHub repo**, create the Render Free web service from `render.yaml`, enter secrets in Render dashboard, and add a free Brevo (or Resend) HTTPS API key + verified sender email.

## Strict Limits Maintained
- `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, external AI spend: **₹0**.
- Independent specialist-approved questions: **0** (all Pending stay Pending).
- Raw historical PDFs / copyrighted excerpts in deploy bundle or Git: **0**.
- Automatic Git commits/pushes: **0**.
