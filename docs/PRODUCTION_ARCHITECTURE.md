# Orbit Production Architecture (INR 0 Private Pilot)

| Layer | Choice | Cost | Key Limits & Design |
|---|---|---|---|
| **Web Host** | **Render Free Web Service** (`render.yaml`, Frankfurt) | ₹0 | No credit card required; 512 MB RAM; 750 free hrs/mo; sleeps after 15m idle (~1m cold start); ephemeral disk. `WEB_CONCURRENCY=1`, `GUNICORN_THREADS=4`. |
| **Database** | **Existing Supabase PostgreSQL 17.12** (schema `orbit`, `pgvector 0.8.2`) | ₹0 | Session pooler port `5432` (`sslmode=verify-full` + `prod-ca-2021.crt`). Separate `orbit_migrator` (DDL only) and `orbit_runtime` (app runtime, least-privilege). |
| **Static Files** | **WhiteNoise** (`CompressedStaticFilesStorage`) | ₹0 | Served directly by Gunicorn; `203` collected assets; no S3/CDN cost. |
| **Email Delivery** | **Brevo v3 HTTPS API** (or **Resend**) via `study.email_backends.HTTPSAPIEmailBackend` | ₹0 | **Port 443 REST API** — required because Render Free blocks outbound SMTP ports 25/465/587. Brevo free: 300/day; Resend free: 100/day. |
| **Portable Data** | `intelligence/data/` (6 excerpt-free JSON files, ~1.0 MB) | ₹0 | Replaces `.audit/` runtime reads cleanly; zero raw PDFs, zero copyrighted text, zero student PII. |
| **AI Mode** | `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1` | ₹0 | Zero outbound paid API calls; deterministic local tutoring, hybrid RAG & offline embeddings only. |

## Why Koyeb Free Was NOT Selected
Official 2026 Koyeb Free documentation requires a **credit card with a $29 pre-authorization hold** for account creation (7–21 day bank release). Render Free requires zero credit card.

## Request Flow
`Student Phone/Laptop → HTTPS (Render TLS) → Gunicorn (1w×4t) → WhiteNoise / Django 5.2 → Supabase PG 17.12 (orbit schema, TLS verify-full)`
- `/healthz/` returns `200 {"status": "ok"}` unauthenticated with zero DB queries and is exempt from `SECURE_SSL_REDIRECT`.
- `build.sh` installs `requirements-production.txt` and runs `collectstatic --noinput` only — it **never** auto-migrates or auto-imports data on restart.
