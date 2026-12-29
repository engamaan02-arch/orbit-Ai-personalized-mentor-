"""Regression tests proving the permanent fail-closed test database guard."""

from __future__ import annotations

from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.test_guard import assert_isolated_test_database


class TestDatabaseIsolationGuardTests(SimpleTestCase):
    def setUp(self):
        self.base = Path("/Users/amaan/Developer/NEET-AI")

    def test_allows_in_memory_and_disposable_sqlite(self):
        assert_isolated_test_database(
            {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}, self.base
        )
        assert_isolated_test_database(
            {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": str(self.base / ".audit" / "disposable_test.sqlite3"),
            },
            self.base,
        )

    def test_refuses_personal_sqlite_db(self):
        with self.assertRaises(ImproperlyConfigured):
            assert_isolated_test_database(
                {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": str(self.base / "db.sqlite3"),
                },
                self.base,
            )

    def test_refuses_hosted_supabase_and_production_env(self):
        with self.assertRaises(ImproperlyConfigured):
            assert_isolated_test_database(
                {
                    "ENGINE": "django.db.backends.postgresql",
                    "HOST": "aws-1-eu-west-1.pooler.supabase.com",
                    "NAME": "postgres",
                },
                self.base,
            )
        with self.assertRaises(ImproperlyConfigured):
            assert_isolated_test_database(
                {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
                self.base,
                env={"ORBIT_ENV": "production"},
            )
