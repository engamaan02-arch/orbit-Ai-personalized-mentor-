# Phase 50 Deployment Readiness Checklist

- **Environment variables:** Template in [`.env.production.example`](../.env.production.example). Key values: `ORBIT_ENV=production`, `ORBIT_DB=postgres`, `DJANGO_SECRET_KEY` (50+ chars), `ORBIT_ALLOWED_HOSTS`, `ORBIT_CSRF_TRUSTED_ORIGINS`, `ORBIT_REGISTRATION_MODE=invite_only`, `ORBIT_REQUIRE_EMAIL_VERIFICATION=1`, `ORBIT_EMAIL_BACKEND=study.email_backends.HTTPSAPIEmailBackend`, `ORBIT_EMAIL_PROVIDER=brevo`, `ORBIT_EMAIL_API_KEY`, `ORBIT_DEFAULT_FROM_EMAIL`, `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`.
- **Database migrations:** Personal SQLite is at `study.0014_student_journey_v2` (`35` migrations, `63` tables). Supabase dev verified read-only at `intelligence.0003_question_intelligence` (`32` migrations, `54` tables, PG `17.12`, `pgvector 0.8.2`). Double-pass local PG `17.12` rehearsal **PASSED** (`11,518` Qs, `0` approved, `0` dupes).
- **Static & HTTPS:** `collectstatic --dry-run` (`203` files), WhiteNoise configured, `check --deploy` clean (only intentional `W021` preload=0), `SESSION_COOKIE_HTTPONLY`, `CSRF_COOKIE_HTTPONLY`, `SameSite=Lax`, `/healthz/` exempt from SSL redirect.
- **Portable non-infringing assets:** `intelligence/data/` (`6` excerpt-free JSON files, `~1.0 MB`, zero raw PDFs or copyrighted stems). Private `.audit/` is **never** deployed.
- **Pending owner approvals & actions before live URL:**
  1. Approve live Supabase backup + `0012→0014` migration + `transfer_academic_pack import`.
  2. Confirm fresh invite-only account for Areeba on online URL.
  3. Push approved repo to private GitHub → deploy `render.yaml` on Render Free → configure secrets & Brevo HTTPS API key.
- **Academic & cost gates:** `0` specialist-approved questions, `0` official NTA final keys, `ORBIT_AI_MODE=off`, `INR 0` spend.
