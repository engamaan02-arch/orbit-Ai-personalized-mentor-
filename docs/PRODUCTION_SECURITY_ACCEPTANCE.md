# Production Security Acceptance Checklist

| Control | Status | Verification Evidence |
|---|---|---|
| `DEBUG=False` when `ORBIT_ENV=production` | **VERIFIED** | `config/settings.py` + `manage.py check --deploy` |
| Dedicated 50+ char `DJANGO_SECRET_KEY` enforced | **VERIFIED** | `ImproperlyConfigured` if missing or `< 50` chars |
| Explicit `ORBIT_ALLOWED_HOSTS` (no `*`) | **VERIFIED** | `config/settings.py` + `check --deploy` |
| `SESSION_COOKIE_SECURE` & `CSRF_COOKIE_SECURE` | **VERIFIED** | `config/settings.py` (`not DEBUG`) |
| `SESSION_COOKIE_HTTPONLY` & `CSRF_COOKIE_HTTPONLY` | **VERIFIED** | Zero JS cookie reads confirmed; flags enabled |
| `SameSite=Lax` on session & CSRF cookies | **VERIFIED** | `config/settings.py` |
| `SECURE_SSL_REDIRECT` (`/healthz/` exempt) | **VERIFIED** | `SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]` |
| `SECURE_HSTS_SECONDS=31536000`, `subdomains=1` | **VERIFIED** | `check --deploy` (only intentional `W021` preload=0) |
| `X_FRAME_OPTIONS=DENY`, `NOSNIFF`, `same-origin` | **VERIFIED** | `config/settings.py` |
| PostgreSQL TLS `verify-full` + least-privilege runtime role | **VERIFIED** | `orbit_runtime` denied `django_migrations`; `postgres`/`service_role` refused |
| Fail-closed `Preview` & `/historical/` (`403` default) | **VERIFIED** | PG `17.12` E2E: ungranted student & `p50_bob` got `403` |
| Cross-account ownership isolation | **VERIFIED** | Full `364/364` SQLite + `364/364` PG `17.12` + E2E check |
| Git secret/DB/PDF hygiene | **VERIFIED** | `git ls-files` clean; `.env*`, `*.sqlite3*`, `.audit/`, `backups/` ignored |
| External AI blocked (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`) | **VERIFIED** | INR 0 spend enforced |
| Live HTTPS URL TLS & live email dispatch | **NOT ATTEMPTED** | Awaiting owner-approved Render + Brevo setup |
