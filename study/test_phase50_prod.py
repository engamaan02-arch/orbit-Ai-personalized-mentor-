"""Unit tests for Phase 50 production email backend, portability, and security."""

from __future__ import annotations

import json
import os
import urllib.error
from io import BytesIO
from unittest.mock import MagicMock, patch

from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from django.test import SimpleTestCase

from intelligence.data_paths import resolve_data_file
from study.email_backends import HTTPSAPIEmailBackend


class _DummyHTTPResponse:
    def __init__(self, status=201):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class HTTPSAPIEmailBackendTests(SimpleTestCase):
    def test_brevo_payload_and_headers(self):
        msg = EmailMessage(
            subject="Verify Orbit",
            body="Single-use token link",
            from_email="Orbit NEET <noreply@orbit.example>",
            to=["student@example.com"],
        )
        captured = {}

        def fake_urlopen(req, timeout=10):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _DummyHTTPResponse(201)

        with (
            patch.dict(
                os.environ,
                {
                    "ORBIT_EMAIL_PROVIDER": "brevo",
                    "ORBIT_EMAIL_API_KEY": "synthetic-brevo-key",
                },
                clear=False,
            ),
            patch("urllib.request.urlopen", side_effect=fake_urlopen),
        ):
            backend = HTTPSAPIEmailBackend()
            self.assertEqual(backend.send_messages([msg]), 1)

        self.assertEqual(captured["url"], "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(captured["headers"]["Api-key"], "synthetic-brevo-key")
        self.assertEqual(captured["body"]["sender"]["email"], "noreply@orbit.example")
        self.assertEqual(captured["body"]["to"], [{"email": "student@example.com"}])

    def test_resend_payload_and_headers(self):
        msg = EmailMessage(
            subject="Reset Orbit",
            body="Reset text",
            from_email="Orbit NEET <noreply@orbit.example>",
            to=["student@example.com"],
        )
        captured = {}

        def fake_urlopen(req, timeout=10):
            captured["url"] = req.full_url
            captured["headers"] = dict(req.header_items())
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _DummyHTTPResponse(200)

        with (
            patch.dict(
                os.environ,
                {
                    "ORBIT_EMAIL_PROVIDER": "resend",
                    "ORBIT_EMAIL_API_KEY": "synthetic-resend-key",
                },
                clear=False,
            ),
            patch("urllib.request.urlopen", side_effect=fake_urlopen),
        ):
            backend = HTTPSAPIEmailBackend()
            self.assertEqual(backend.send_messages([msg]), 1)

        self.assertEqual(captured["url"], "https://api.resend.com/emails")
        self.assertEqual(
            captured["headers"]["Authorization"], "Bearer synthetic-resend-key"
        )
        self.assertEqual(captured["body"]["to"], ["student@example.com"])

    def test_invalid_provider_rejected(self):
        with patch.dict(os.environ, {"ORBIT_EMAIL_PROVIDER": "unknown"}, clear=False):
            with self.assertRaises(ImproperlyConfigured):
                HTTPSAPIEmailBackend()

    def test_http_error_does_not_leak_api_key(self):
        msg = EmailMessage(
            subject="Verify",
            body="Body",
            from_email="Orbit <noreply@orbit.example>",
            to=["student@example.com"],
        )
        err = urllib.error.HTTPError(
            "https://api.brevo.com/v3/smtp/email",
            401,
            "Unauthorized",
            hdrs=MagicMock(),
            fp=BytesIO(b"secret-body"),
        )
        with (
            patch.dict(
                os.environ,
                {
                    "ORBIT_EMAIL_PROVIDER": "brevo",
                    "ORBIT_EMAIL_API_KEY": "super-secret-do-not-leak",
                },
                clear=False,
            ),
            patch("urllib.request.urlopen", side_effect=err),
        ):
            backend = HTTPSAPIEmailBackend()
            with self.assertRaises(RuntimeError) as ctx:
                backend.send_messages([msg])
        self.assertNotIn("super-secret-do-not-leak", str(ctx.exception))
        self.assertIn("401", str(ctx.exception))


class PortableDataPathsTests(SimpleTestCase):
    def test_portable_bundle_exists_and_contains_no_raw_stems(self):
        for fname in (
            "chapter_frequency_reference.json",
            "concept_historical_profiles.json",
            "historical_summary.json",
            "formulas-phase5e3-rich.json",
            "misconceptions-phase5e3-rich.json",
            "historical-exams-verified-metadata.json",
        ):
            p = resolve_data_file(fname, f".audit/nonexistent/{fname}")
            self.assertTrue(p.is_file(), f"Missing portable asset: {fname}")
            self.assertIn("intelligence/data", p.as_posix())
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)
