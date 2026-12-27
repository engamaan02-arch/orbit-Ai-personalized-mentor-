"""Local only. Exercise a PostgreSQL logical backup in a second empty schema."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, transaction
from django.test import TransactionTestCase

from .postgres_checks import local_only
from .postgres_fixture import snapshot


class Recovery(TransactionTestCase):
    def test_logical_restore(self):
        local_only()
        self.assertFalse(User.objects.exists())
        with TemporaryDirectory() as directory, connection.cursor() as cursor:
            source = Path(directory) / "synthetic.json"
            subprocess.run(
                [sys.executable, "-m", "study.postgres_fixture", str(source)],
                check=True,
            )
            # loaddata closes its connection when called in autocommit mode.
            with transaction.atomic():
                call_command("loaddata", str(source), verbosity=0)
            # Back up what PostgreSQL stored, independently of the inbound fixture.
            rows = snapshot()
            self.assertTrue(rows)

            def canonical(records):
                return json.dumps(records, sort_keys=True, allow_nan=False)

            archive = Path(directory) / "logical.json"
            with archive.open("x", encoding="utf8") as stream:
                stream.write(canonical(rows))
            cursor.execute("CREATE SCHEMA orbit_restore_test")
            cursor.execute("SET search_path TO orbit_restore_test")
            try:
                cursor.execute("SELECT current_schema(),to_regclass('auth_user')")
                self.assertEqual(cursor.fetchone(), ("orbit_restore_test", None))
                call_command("migrate", interactive=False, verbosity=0)
                self.assertFalse(User.objects.exists())
                with transaction.atomic():
                    call_command("loaddata", str(archive), verbosity=0)
                cursor.execute("SELECT current_schema()")
                self.assertEqual(cursor.fetchone()[0], "orbit_restore_test")
                connection.check_constraints()
                self.assertTrue(
                    canonical(snapshot()) == canonical(rows), "Restored values differ"
                )
                self.assertIsNotNone(
                    authenticate(username="bench-6", password="synthetic-fixture-only")
                )
                User.objects.create_user("restore-sequence-probe")
                cursor.execute("SELECT count(*) FROM django_migrations")
                print(
                    "Restored synthetic rows",
                    len(rows),
                    "migration ledger",
                    cursor.fetchone()[0],
                )
            finally:
                cursor.execute("RESET search_path")
            self.assertTrue(canonical(snapshot()) == canonical(rows), "Source changed")
