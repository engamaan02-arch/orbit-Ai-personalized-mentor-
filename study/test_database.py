"""Target-selection regressions. No server access."""

from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.database import database
from config.test_runner import guard_test_target


class DatabaseSelection(SimpleTestCase):
    root = Path(__file__).parent
    lab = {
        "ORBIT_ENV": "test",
        "ORBIT_DB": "postgres",
        "ORBIT_PG_PASSWORD": "synthetic",
    }
    _ca_file = next(
        (
            str(p)
            for p in (Path("/etc/ssl/cert.pem"), Path("/etc/ssl/certs/ca-certificates.crt"))
            if p.is_file()
        ),
        str(Path(__file__).resolve()),
    )
    hosted = dict(
        lab,
        ORBIT_ENV="development",
        ORBIT_PG_HOST="db.example.invalid",
        ORBIT_PG_NAME="postgres",
        ORBIT_PG_PORT="5432",
        ORBIT_PG_MODE="session",
        ORBIT_PG_USER="runtime.example",
        ORBIT_PG_CA=_ca_file,
    )

    def test_sqlite(self):
        self.assertEqual(database({}, self.root)["NAME"], self.root / "db.sqlite3")
        self.assertEqual(database({}, self.root, testing=True)["NAME"], ":memory:")
        self.assertEqual(
            database({"ORBIT_ENV": "test"}, self.root)["OPTIONS"],
            {"transaction_mode": "IMMEDIATE"},
        )

    def test_pinned_lab(self):
        db = database(self.lab, self.root, testing=True)
        self.assertEqual(
            (db["HOST"], db["PORT"], db["NAME"], db["TEST"]["NAME"]),
            ("127.0.0.1", 55432, "orbit_lab", "test_orbit_lab"),
        )
        self.assertNotIn("transaction_mode", db["OPTIONS"])
        for key in (
            "ORBIT_PG_HOST",
            "ORBIT_PG_NAME",
            "PGSERVICE",
            "PGHOSTADDR",
            "PGOPTIONS",
        ):
            with self.assertRaises(ImproperlyConfigured):
                database({**self.lab, key: "other"}, self.root, testing=True)

    def test_no_hosted_tests_or_silent_fallback(self):
        for stage in ("development", "production", "lab"):
            with self.assertRaises(ImproperlyConfigured):
                database(dict(self.hosted, ORBIT_ENV=stage), self.root, testing=True)
        for env in (
            {"ORBIT_ENV": "production"},
            {"ORBIT_DB": "postgres"},
            {"ORBIT_PG_PASSWORD": "x"},
            {"ORBIT_ENV": "typo"},
            dict(self.lab, ORBIT_PG_PASSWORD=""),
        ):
            with self.assertRaises(ImproperlyConfigured):
                database(env, self.root)

    def test_runner_checks_resolved_target(self):
        safe = database(self.lab, self.root)
        guard_test_target("test", safe)
        for stage, db in [
            ("development", database(self.hosted, self.root)),
            ("test", dict(safe, HOST="other")),
            ("test", dict(safe, TEST={"NAME": "orbit_lab"})),
            ("lab", safe),
            ("local", database({}, self.root)),
        ]:
            with self.assertRaises(ImproperlyConfigured):
                guard_test_target(stage, db)

    def test_verified_connections_only(self):
        for mode in ("direct", "session"):
            db = database(dict(self.hosted, ORBIT_PG_MODE=mode), self.root)
            self.assertEqual(db["OPTIONS"]["sslmode"], "verify-full")
            self.assertEqual(db["CONN_MAX_AGE"], 0)
        for change in (
            dict(ORBIT_PG_CA="missing"),
            dict(ORBIT_PG_MODE="transaction"),
            dict(ORBIT_PG_PORT="6543"),
            dict(ORBIT_PG_USER="postgres.project"),
            dict(ORBIT_PG_NAME="host=other"),
        ):
            with self.assertRaises(ImproperlyConfigured):
                database(self.hosted | change, self.root)
