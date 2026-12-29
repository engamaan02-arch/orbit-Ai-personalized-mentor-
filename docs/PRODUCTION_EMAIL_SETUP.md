# Production Email Delivery Setup (Port 443 HTTPS API)

## Why Standard SMTP Fails on Render Free
Render's official documentation confirms outbound SMTP ports **25, 465, and 587 are blocked** on Free web services (`TimeoutError: Connection timed out`). Use an HTTPS REST API over **Port 443** instead.

## Implemented Backend
[`study/email_backends.py`](../study/email_backends.py) — zero extra dependencies (Python stdlib `urllib.request`), never logs API keys, recipient emails, or tokens.

## Recommended Free Providers (INR 0)
| Provider | Free Tier Limit | Custom Domain Required? |
|---|---|---|
| **Brevo** (default) | **300 emails/day** (~9,000/mo, no credit card) | No (can verify a single sender email address!) |
| **Resend** | **100 emails/day**, 3,000/mo hard cap | Requires verified domain for arbitrary recipients |

## Setup Steps (Brevo — Recommended for ₹0 Pilot)
1. Create a free Brevo account and verify your sender email address (e.g., your Gmail/pilot address).
2. Generate an API v3 key under **SMTP & API → API Keys**.
3. In Render Dashboard → Environment, set:
   - `ORBIT_EMAIL_BACKEND=study.email_backends.HTTPSAPIEmailBackend`
   - `ORBIT_EMAIL_PROVIDER=brevo`
   - `ORBIT_EMAIL_API_KEY=<your-brevo-api-key>`
   - `ORBIT_DEFAULT_FROM_EMAIL=Orbit NEET <your-verified-sender@example.com>`
4. Test by registering a test invite account and confirming verification + password reset emails arrive promptly (and links use `https://<app>.onrender.com/...`).

*Local/offline testing:* Keep `ORBIT_EMAIL_BACKEND=django.core.mail.backends.locmem.EmailBackend` or `console.EmailBackend`. No real emails are ever sent during automated tests.
