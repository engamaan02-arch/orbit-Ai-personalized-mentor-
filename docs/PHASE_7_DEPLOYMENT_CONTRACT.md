# Phase 7 Deployment Preparation Contract

**Status:** Preparation documentation only — **public deployment NOT started**, **Supabase untouched**, **no paid hosting created**.

## 1. Environment Variables (Required for Hosted Production)

| Variable | Value / Requirement | Notes |
|---|---|---|
| `ORBIT_ENV` | `production` (or `development`) | Activates strict security & Postgres rules in `config/database.py` |
| `ORBIT_DB` | `postgres` | SQLite disallowed in hosted modes |
| `ORBIT_PG_HOST`, `ORBIT_PG_PORT`, `ORBIT_PG_NAME`, `ORBIT_PG_USER`, `ORBIT_PG_PASSWORD`, `ORBIT_PG_CA` | Restricted `orbit_runtime` role + verified TLS CA | Never expose in browser or commit to Git |
| `ORBIT_AI_MODE` | `off` | Keep disabled until legal/budget clearance |
| `ORBIT_AI_STOP` | `1` | Hard external API kill switch (INR 0) |
| `DJANGO_SECRET_KEY` | Strong unique secret | Rotate independently per environment |
| `DJANGO_ALLOWED_HOSTS` | Explicit domain(s) | Never `*` in production |
| `CSRF_TRUSTED_ORIGINS` | Explicit `https://` origin(s) | Required for login & POST forms behind proxy |

## 2. Production Security Checklist (Closes Local Warnings W004/W008/W012/W016/W018)

- Set `DEBUG = False`.
- Enable `SECURE_SSL_REDIRECT = True` (`W008`).
- Enable `SESSION_COOKIE_SECURE = True` (`W012`) & `CSRF_COOKIE_SECURE = True` (`W016`).
- Enable `SECURE_HSTS_SECONDS` after confirming working HTTPS (`W004`).
- Serve behind WSGI/ASGI server (e.g. `gunicorn` / `uvicorn` behind TLS proxy) — never `manage.py runserver`.
- Collect static assets with `python manage.py collectstatic --noinput` (serve locally bundled KaTeX, CSS, and JS — zero remote CDN dependency!).

## 3. Database, Backup & Content Sync Honesty

- **Critical:** A `git push` does **NOT** synchronize personal `db.sqlite3`, `.audit/` staging packs, backups, or Supabase rows!
- Run migrations separately using the authorized migration role (never `orbit_runtime`) after verified backup & disposable restore rehearsal.
- Supabase Free tier does **NOT** include managed PITR — maintain external encrypted logical backups and verify periodic restoration.
- Keep `Data API` OFF and verify `PUBLIC`/API roles have zero access to private Orbit tables.

## 4. Free-Hosting & Latency Notes

- Measured Ireland Session pooler latency (`Phase 4C.1`): `~193 ms` median SQL round trip — colocate app host in the same region as PostgreSQL before opening to regular student traffic.
- Pure-Python Hybrid RAG (`BM25 + feature-hash/pgvector`) needs **`~20 MB` peak Python RAM** even at `10,000` chunks — fits easily inside low-memory free-tier containers.

## 5. Academic & AI Activation Gates (Must Pass Separately!)

- Independent human specialist sign-off (`orbit_uploader != orbit_reviewer`) on at least the P0 slice (`ohm`/`mole`/`cell`).
- Written permissions for NTA historical papers/keys and NCERT content; respect OpenStax 2e AI/LLM clause.
- Legal/age/privacy clearance & budget approval before turning `ORBIT_AI_MODE` away from `off`.
