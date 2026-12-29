"""Zero-dependency HTTPS (port 443) transactional email backend for cloud free tiers.

Render Free blocks outbound SMTP ports 25, 465, and 587. This backend dispatches
Django EmailMessage payloads via HTTPS REST API (Port 443) using Python stdlib only.

Supported providers via `ORBIT_EMAIL_PROVIDER`:
- `brevo` (default): Brevo v3 SMTP REST API (`https://api.brevo.com/v3/smtp/email`)
- `resend`: Resend REST API (`https://api.resend.com/emails`)

Required environment variables when enabled:
- `ORBIT_EMAIL_BACKEND=study.email_backends.HTTPSAPIEmailBackend`
- `ORBIT_EMAIL_PROVIDER=brevo` or `resend`
- `ORBIT_EMAIL_API_KEY=<secret>`
- `ORBIT_DEFAULT_FROM_EMAIL=Orbit NEET <verified-sender@example.com>`

Never logs API keys, raw recipient emails, verification links, or reset tokens.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from email.utils import parseaddr

from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend


def _parse_sender(raw: str) -> tuple[str, str]:
    name, addr = parseaddr(raw or "")
    if not addr or "@" not in addr:
        raise ImproperlyConfigured("Invalid ORBIT_DEFAULT_FROM_EMAIL address.")
    return (name or "Orbit NEET").strip()[:80], addr.strip()


class HTTPSAPIEmailBackend(BaseEmailBackend):
    def __init__(self, fail_silently: bool = False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.provider = os.getenv("ORBIT_EMAIL_PROVIDER", "brevo").strip().lower()
        self.api_key = os.getenv("ORBIT_EMAIL_API_KEY", "").strip()
        self.timeout = max(3, min(20, int(os.getenv("ORBIT_EMAIL_TIMEOUT", "10"))))
        if self.provider not in {"brevo", "resend"}:
            raise ImproperlyConfigured("ORBIT_EMAIL_PROVIDER must be 'brevo' or 'resend'.")

    def _build_request(self, message) -> urllib.request.Request:
        if not self.api_key:
            raise RuntimeError("Missing ORBIT_EMAIL_API_KEY.")
        sender_name, sender_email = _parse_sender(message.from_email)
        recipients = [addr for addr in (message.to or []) if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", addr)]
        if not recipients:
            raise ValueError("No valid recipients.")

        if self.provider == "brevo":
            payload = {
                "sender": {"name": sender_name, "email": sender_email},
                "to": [{"email": r} for r in recipients],
                "subject": message.subject or "",
                "textContent": message.body or "",
            }
            url = "https://api.brevo.com/v3/smtp/email"
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "api-key": self.api_key,
            }
        else:
            payload = {
                "from": f"{sender_name} <{sender_email}>",
                "to": recipients,
                "subject": message.subject or "",
                "text": message.body or "",
            }
            url = "https://api.resend.com/emails"
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            }

        data = json.dumps(payload).encode("utf-8")
        return urllib.request.Request(url, data=data, headers=headers, method="POST")

    def send_messages(self, email_messages) -> int:
        sent = 0
        for message in email_messages or []:
            try:
                req = self._build_request(message)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    if 200 <= resp.status < 300:
                        sent += 1
                    elif not self.fail_silently:
                        raise RuntimeError(f"Email provider returned HTTP {resp.status}.")
            except urllib.error.HTTPError as exc:
                if not self.fail_silently:
                    raise RuntimeError(f"Email provider rejected request (HTTP {exc.code}).") from None
            except Exception as exc:
                if not self.fail_silently:
                    raise RuntimeError(f"Email dispatch failed ({type(exc).__name__}).") from None
        return sent
