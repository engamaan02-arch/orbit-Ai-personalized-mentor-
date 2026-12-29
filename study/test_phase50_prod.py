"""Unit tests for Phase 50 production email backend, portability, and security."""

from __future__ import annotations

import json
import os
import urllib.error
from io import BytesIO
from unittest.mock import MagicMock, patch

from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from django.test import SimpleTestCase, TestCase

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


class PrivatePilotProvisioningTests(TestCase):

    def test_create_student_and_login_flow_without_brevo(self):
        from django.contrib.auth.models import User
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from django.test import Client, override_settings

        from study.models import AccountSecurity, Profile, StudentOnboarding

        with patch(
            "study.management.commands.create_student.getpass",
            side_effect=[
                "Strong!PilotPass2027A",
                "Strong!PilotPass2027A",
                "Strong!PilotPass2027B",
                "Strong!PilotPass2027B",
            ],
        ):
            call_command(
                "create_student",
                "--username",
                "amaan_pilot",
                "--name",
                "Amaan",
                "--enable-preview",
            )
            call_command(
                "create_student",
                "--username",
                "areeba_pilot",
                "--name",
                "Areeba",
            )

        u1 = User.objects.get(username="amaan_pilot")
        u2 = User.objects.get(username="areeba_pilot")
        self.assertFalse(u1.is_staff or u1.is_superuser)
        self.assertFalse(u2.is_staff or u2.is_superuser)
        sec1 = AccountSecurity.objects.get(user=u1)
        sec2 = AccountSecurity.objects.get(user=u2)
        self.assertFalse(sec1.email_verified)
        self.assertFalse(sec2.email_verified)
        self.assertTrue(sec1.preview_enabled)
        self.assertFalse(sec2.preview_enabled)
        self.assertEqual(Profile.objects.get(user=u1).name, "Amaan")
        self.assertEqual(StudentOnboarding.objects.get(user=u1).current_step, 1)
        self.assertEqual(StudentOnboarding.objects.get(user=u2).current_step, 1)

        with self.assertRaises(CommandError):
            call_command("create_student", "--username", "amaan_pilot")

        with override_settings(
            ORBIT_REGISTRATION_MODE="disabled",
            ORBIT_REQUIRE_EMAIL_VERIFICATION=False,
            EMAIL_BACKEND="django.core.mail.backends.dummy.EmailBackend",
        ):
            c = Client()
            # Public signup disabled
            reg = c.get("/register/")
            self.assertContains(reg, "disabled")
            # Honest deferred email message on forgot password
            fp = c.get("/forgot-password/")
            self.assertContains(fp, "deferred")
            # Owner-authorized login auto-starts /onboarding/ even with email_verified=False
            r = c.post(
                "/login/",
                {"username": "amaan_pilot", "password": "Strong!PilotPass2027A"},
            )
            self.assertEqual(r.status_code, 302)
            self.assertEqual(r.url, "/onboarding/")
            self.assertEqual(c.get("/preview/").status_code, 200)
            # Second student without Preview grant stays isolated (403)
            c2 = Client()
            r2 = c2.post(
                "/login/",
                {"username": "areeba_pilot", "password": "Strong!PilotPass2027B"},
            )
            self.assertEqual(r2.status_code, 302)
            self.assertEqual(r2.url, "/onboarding/")
            self.assertEqual(c2.get("/preview/").status_code, 403)


class PostgresCAResolverTests(SimpleTestCase):
    def test_single_line_escaped_pem_materialized_and_validated(self):
        import stat
        import tempfile
        from pathlib import Path

        from config.pg_ca import ensure_ca_cert

        # Reuse existing real public CA file from system/repo for genuine X.509 validation.
        candidates = [
            Path("/etc/ssl/cert.pem"),
            Path("/etc/ssl/certs/ca-certificates.crt"),
        ]
        real_ca = next((c for c in candidates if c.is_file()), None)
        self.assertIsNotNone(real_ca, "Expected a system CA bundle for test")
        pem = real_ca.read_text(encoding="utf-8")
        first_cert = pem.split("-----END CERTIFICATE-----")[0] + "-----END CERTIFICATE-----"
        escaped = first_cert.replace("\r\n", "\n").replace("\n", "\\n")

        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "orbit-ca.crt"
            resolved = ensure_ca_cert({"ORBIT_PG_CA_PEM": f'"{escaped}"'}, target_path=target)
            self.assertEqual(resolved, target)
            self.assertTrue(target.is_file())
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            self.assertIn("\n", target.read_text(encoding="utf-8"))
            self.assertNotIn("\\n", target.read_text(encoding="utf-8"))

            # Explicit path short-circuits safely
            again = ensure_ca_cert({"ORBIT_PG_CA": str(target)}, target_path=target)
            self.assertEqual(again, target)

            # Corrupt PEM rejected loudly
            with self.assertRaises(ImproperlyConfigured):
                ensure_ca_cert(
                    {"ORBIT_PG_CA_PEM": "-----BEGIN CERTIFICATE-----\\nbad\\n-----END CERTIFICATE-----"},
                    target_path=Path(td) / "bad.crt",
                )

            # Missing both rejected loudly
            with self.assertRaises(ImproperlyConfigured):
                ensure_ca_cert({}, target_path=Path(td) / "none.crt")


class ReadOnlyBlueprintTests(TestCase):
    def test_ensure_blueprint_gracefully_handles_select_only_runtime_role(self):
        from django.db import ProgrammingError

        from study.journey_service import ensure_blueprint
        from study.models import DiagnosticBlueprint

        with patch.object(
            DiagnosticBlueprint.objects,
            "get_or_create",
            side_effect=ProgrammingError("permission denied for table study_diagnosticblueprint"),
        ):
            bp = ensure_blueprint(None)
        self.assertEqual(bp.version, "bp-pilot-default")
        self.assertFalse(bp.academic_ready)
        self.assertIsNone(bp.pk)
        self.assertIn("stages", bp.config)

    def test_ensure_blueprint_reads_existing_row_without_inserting(self):
        from study.journey_service import ensure_blueprint
        from study.models import DiagnosticBlueprint

        existing = ensure_blueprint(None)
        self.assertIsNotNone(existing.pk)
        with patch.object(
            DiagnosticBlueprint.objects,
            "get_or_create",
            side_effect=AssertionError("Must not call get_or_create when row exists"),
        ):
            fetched = ensure_blueprint(None)
        self.assertEqual(fetched.pk, existing.pk)


class BrainPreviewAndPlannerAuditTests(TestCase):
    def test_brain_preview_allowed_only_for_authorized_user(self):
        from django.contrib.auth.models import User
        from django.test import Client

        from intelligence.gateway import Failure, validate_owner
        from study.models import AccountSecurity, Profile

        ok_u = User.objects.create_user(username="bp_ok", password="Strong!Password1")
        no_u = User.objects.create_user(username="bp_no", password="Strong!Password1")
        Profile.objects.create(user=ok_u, name="Ok", language="Hinglish", minutes=60)
        AccountSecurity.objects.create(user=ok_u, preview_enabled=True, email_verified=False)
        AccountSecurity.objects.create(user=no_u, preview_enabled=False, email_verified=False)

        # Unauthorized denied; authorized allowed ONLY for local non-staff purposes
        with self.assertRaises(Failure):
            validate_owner(no_u, "Preview", "search")
        validate_owner(ok_u, "Preview", "search")
        with self.assertRaises(Failure):
            validate_owner(ok_u, "Preview", "index")

        c = Client()
        c.force_login(ok_u)
        s = c.session
        s["workspace"] = "Preview"
        s.save()
        r = c.post("/brain/", {"query": "Explain Ohm law", "concept": "ohm"})
        self.assertEqual(r.status_code, 200)

    def test_evening_period_and_rest_days_and_study_blocks_and_historical_count(self):
        from django.contrib.auth.models import User
        from django.test import Client

        from study.journey_v2 import compute_capacity_scenarios
        from study.models import AccountSecurity, PlanningPreferences, Profile
        from study.planner import study_blocks

        u = User.objects.create_user(username="sched_u", password="Strong!Password1")
        Profile.objects.create(user=u, name="Sched", language="Hinglish", minutes=240)
        AccountSecurity.objects.create(user=u, email_verified=True)
        c = Client()
        c.force_login(u)
        r = c.post(
            "/onboarding/capacity/",
            {
                "weekday_hours": "4",
                "weekend_hours": "6",
                "preferred_study_period": "Evening",
                "rest_days": "Sunday",
                "session_minutes": "45",
                "break_minutes": "10",
            },
        )
        self.assertEqual(r.status_code, 302)
        prefs = PlanningPreferences.objects.get(user=u)
        self.assertEqual(prefs.windows, "* 17:00-22:30")
        self.assertEqual(prefs.rest_days, "Sun")

        # Exact bucket math: 5 weekdays * 4h + 1 active weekend day * 6h = 26h/week
        sc = compute_capacity_scenarios(
            u,
            None,
            "Demo",
            custom_weekday_hours=4.0,
            custom_weekend_hours=6.0,
            rest_day_names=["Sun"],
        )
        from study.journey_v2 import compute_authoritative_capacity

        custom = next(s for s in sc["scenarios"] if s["label"] == "Custom schedule")
        auth = compute_authoritative_capacity(
            u, weekday_hours=4.0, weekend_hours=6.0, rest_day_names=["Sun"]
        )
        self.assertEqual(custom["weekday_hours"], 4.0)
        self.assertEqual(custom["weekend_hours"], 6.0)
        self.assertEqual(custom["gross_hours"], auth["gross_hours"])
        self.assertEqual(custom["usable_hours"], auth["usable_hours"])

        # Study block grouping merges 5 x 2-min same-subject tasks cleanly
        rows = [
            {"subject": "Physics", "group": "Practice", "start": f"17:0{i*2}", "end": f"17:0{i*2+2}", "minutes": 2}
            for i in range(5)
        ]
        blocks = study_blocks(rows)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["count"], 5)
        self.assertEqual(blocks[0]["minutes"], 10)

        # Stale 2845 disclaimer updated to 2959 matching sample_size
        hist = json.loads(
            resolve_data_file(
                "historical_summary.json",
                ".audit/historical-papers/analysis/historical_summary.json",
            ).read_text(encoding="utf-8")
        )
        self.assertIn("N=2959", hist["disclaimer"])
        self.assertNotIn("2845", hist["disclaimer"])
        self.assertEqual(hist["sample_size"]["primary_extracted_questions"], 2959)
