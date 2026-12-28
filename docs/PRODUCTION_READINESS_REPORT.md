# Phase 7A — Production Deployment Readiness Report

**Date:** 29 December 2026  
**Deployment Status:** **NOT DEPLOYED** (audit & hardening only; live hosting deferred)  
**External AI Expenditure:** **INR 0**

## 1. Hardening Applied in Phase 7A

- **`config/settings.py`:**
  - `STATIC_ROOT = BASE_DIR / "staticfiles"` (ready for `collectstatic`).
  - `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SECURE_REFERRER_POLICY = "same-origin"`, `X_FRAME_OPTIONS = "DENY"`.
  - Under `ORBIT_ENV in ("development", "production")`: explicit `ORBIT_ALLOWED_HOSTS` (wildcard banned), `ORBIT_CSRF_TRUSTED_ORIGINS`, `SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` (default `31536000`), `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, and `CONN_MAX_AGE` (default `60`).
- **`config/urls.py`:** Added `@login_not_required` lightweight **`/healthz/`** liveness endpoint returning `{"status": "ok"}` (zero DB queries, zero PII, zero secrets).
- **`config/database.py`:** Strictly refuses `ORBIT_ENV=production` with SQLite (requires explicit PostgreSQL TLS credentials).

## 2. Verification Summary

- **`node --check`:** **`8/8`** static JS files clean.
- **Ruff (`format` + `check`):** Clean across all Phase 7A files.
- **Chrome desktop (`1440×900`) & mobile (`390×844`):** `/healthz/` **`200`**, `/login/` **`200`**, **`0`** overflows, **`0`** broken assets.
- **Migration drift:** `No changes detected` (`0` new migrations).

## 3. Remaining External Items Before Go-Live

1. Hosted WSGI/ASGI runtime choice (e.g., Gunicorn + WhiteNoise or reverse-proxy static serving) and real domain HTTPS certificate.
2. Live Supabase academic-only transfer (separately authorized; currently rehearsed on local PG 17.12 only).
3. Human academic review & approval (`0` Approved currently).
4. Native PostgreSQL automated backup/PITR verification for production recovery.
5. Physical-device mobile acceptance testing.
