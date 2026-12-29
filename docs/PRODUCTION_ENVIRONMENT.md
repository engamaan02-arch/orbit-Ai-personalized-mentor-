# Production Environment Reference

Template: [`.env.production.example`](../.env.production.example) (never commit real secret values).

| Variable | Value / Source | Secret? |
|---|---|---|
| `PYTHON_VERSION` | `3.12.9` (Render) | No |
| `ORBIT_ENV` | `production` | No |
| `ORBIT_DB` | `postgres` | No |
| `DJANGO_SECRET_KEY` | Random 50+ char (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) | **Yes** |
| `ORBIT_ALLOWED_HOSTS` | `<your-app>.onrender.com` (explicit, no wildcards) | No |
| `ORBIT_CSRF_TRUSTED_ORIGINS` | `https://<your-app>.onrender.com` | No |
| `ORBIT_SSL_REDIRECT` | `1` | No |
| `ORBIT_HSTS_SECONDS` | `31536000` | No |
| `ORBIT_HSTS_SUBDOMAINS` | `1` | No |
| `ORBIT_HSTS_PRELOAD` | `0` (pilot subdomain) | No |
| `ORBIT_PG_MODE` | `session` | No |
| `ORBIT_PG_PORT` | `5432` | No |
| `ORBIT_PG_NAME` | `postgres` | No |
| `ORBIT_PG_HOST` | Supabase Session pooler host (`aws-*-eu-west-1.pooler.supabase.com`) | No |
| `ORBIT_PG_USER` | `orbit_runtime.<project_ref>` (NEVER `postgres` or `service_role`) | No |
| `ORBIT_PG_PASSWORD` | `orbit_runtime` password | **Yes** |
| `ORBIT_PG_CA_PEM` | Contents of public `prod-ca-2021.crt` (written to `/tmp/orbit-pg-ca.crt` `0600` by `start.sh`) | No (public CA) |
| `ORBIT_DB_CONN_MAX_AGE` | `60` | No |
| `ORBIT_REGISTRATION_MODE` | `invite_only` | No |
| `ORBIT_REQUIRE_EMAIL_VERIFICATION` | `1` | No |
| `ORBIT_EMAIL_BACKEND` | `study.email_backends.HTTPSAPIEmailBackend` | No |
| `ORBIT_EMAIL_PROVIDER` | `brevo` (or `resend`) | No |
| `ORBIT_EMAIL_API_KEY` | Brevo/Resend API key | **Yes** |
| `ORBIT_DEFAULT_FROM_EMAIL` | `Orbit NEET <verified-sender@domain>` | No |
| `ORBIT_AI_MODE` | `off` | No |
| `ORBIT_AI_STOP` | `1` | No |
| `ORBIT_AI_EMBEDDING` | `1` | No |
| `ORBIT_AI_VECTOR` | `portable` | No |
