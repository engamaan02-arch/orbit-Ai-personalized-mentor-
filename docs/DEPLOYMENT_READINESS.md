# Phase 50 Deployment Readiness Checklist

- **Environment variables:** `ORBIT_ENV=production`, `ORBIT_DB=postgres`, `ORBIT_ALLOWED_HOSTS`, `ORBIT_CSRF_TRUSTED_ORIGINS`, `ORBIT_REGISTRATION_MODE=invite_only`, `ORBIT_REQUIRE_EMAIL_VERIFICATION=1`, `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, SMTP credentials (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`).
- **Database migrations:** Personal SQLite is at `study.0014_student_journey_v2` (`35` migrations, `63` tables). Supabase dev remains at `intelligence.0003_question_intelligence` (`32` migrations, `54` tables) — requires controlled backup/rehearsal before applying `study.0012` → `0013` → `0014`.
- **Static & HTTPS:** Run `collectstatic`, serve via WhiteNoise/Nginx behind TLS with `SESSION_COOKIE_SECURE=1`, `CSRF_COOKIE_SECURE=1`, HSTS enabled.
- **Git-ignored local dependencies (NOT present in cloud deploy unless safely packaged):**
  - `.audit/historical-papers/incoming/*.pdf` & extracted raw text — **DO NOT UPLOAD** without verified redistribution rights!
  - Permitted non-infringing aggregate JSON (`chapter_frequency_reference.json`, aggregate `historical_summary.json` without excerpts) may be packaged safely after rights review.
  - Original approved question bank & `nmc-2026-map2` syllabus must be exported via authorized idempotent importer once specialist review approves items.
- **Production blockers remaining:** Production SMTP provider, PostgreSQL 17.12 suite re-run for `0014`, Supabase migration rehearsal, specialist academic approvals (`0` approved currently), official NTA final keys (`0` acquired).
