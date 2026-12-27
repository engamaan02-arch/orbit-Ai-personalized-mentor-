"""Offline checks. Never read the real credential file or contact a pooler."""

import io
from unittest.mock import patch

from django.test import SimpleTestCase

from config import supabase_preflight as probe


class PreflightTests(SimpleTestCase):
    def template(self, **overrides):
        ref = "a" * 20
        values = (
            probe.FIXED
            | dict(
                ORBIT_PROJECT_REF=ref,
                ORBIT_PG_HOST="aws-0-eu-west-1.pooler.supabase.com",
                ORBIT_BOOTSTRAP_USER="postgres." + ref,
                ORBIT_BOOTSTRAP_PASSWORD=" #a=@% $() ' / \\ ",
                ORBIT_PG_CA="/synthetic/root.crt",
                DJANGO_SECRET_KEY="x" * 64,
            )
            | overrides
        )
        return "\n".join(f"{k}={v}" for k, v in values.items())

    def test_literal_password(self):
        text = self.template()
        self.assertEqual(
            probe.parse(text)["ORBIT_BOOTSTRAP_PASSWORD"], " #a=@% $() ' / \\ "
        )

    def test_pinned_endpoint(self):
        for field, value in (
            ("ORBIT_PROJECT_REF", "b" * 20),
            ("ORBIT_PG_PORT", "6543"),
            ("ORBIT_PG_MODE", "transaction"),
            ("ORBIT_ENV", "production"),
            ("ORBIT_PG_HOST", "aws-1-eu-west-1.pooler.supabase.com.other.invalid"),
            ("ORBIT_PG_HOST", "aws-0-us-east-1.pooler.supabase.com"),
            ("ORBIT_BOOTSTRAP_PASSWORD", ""),
        ):
            with self.assertRaises(probe.Refused):
                probe.parse(self.template(**{field: value}))

    def test_role_profiles_cannot_be_interchanged(self):
        for role in ("runtime", "migrator"):
            text = (
                self.template()
                .replace("ORBIT_BOOTSTRAP_", "ORBIT_PG_")
                .replace("USER=postgres.", f"USER=orbit_{role}.")
            )
            self.assertEqual(probe.parse(text, role)["ORBIT_ENV"], "development")
            with self.assertRaises(probe.Refused):
                probe.parse(text, "migrator" if role == "runtime" else "runtime")
            with self.assertRaises(probe.Refused):
                probe.parse(text)
            with self.assertRaises(probe.Refused):
                probe.parse(self.template(), role)

    def test_no_override(self):
        for extra in [
            "ORBIT_PROJECT_REF=x",
            "PGHOSTADDR=localhost",
            "ORBIT_PG_PASSWORD=test",
        ]:
            with self.assertRaises(probe.Refused):
                probe.parse(self.template() + "\n" + extra)

    def test_error_redaction(self):
        with (
            patch.object(probe, "read_private", return_value={}),
            patch.object(
                probe, "inspect_project", side_effect=RuntimeError("sensitive text")
            ),
            patch("sys.stderr", new_callable=io.StringIO) as output,
        ):
            self.assertEqual(probe.main(), 1)
            self.assertNotIn("sensitive text", output.getvalue())
