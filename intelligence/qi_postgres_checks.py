"""PostgreSQL concurrency and 0002 -> 0003 migration rehearsal for Phase 5C."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, connections
from django.test import TransactionTestCase, override_settings

from study.models import AcademicSource, Concept, Profile
from study.postgres_checks import local_only

from . import qi_service
from .documents import ingest
from .models import QuestionCandidate
from .retrieval import index_document


@override_settings(
    ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
)
class QiPostgresChecks(TransactionTestCase):
    def setUp(self):
        local_only()

    def test_concurrent_review_consistent(self):
        call_command("seed_demo")
        staff = User.objects.create_superuser("pg-qi-staff")
        reviewer = User.objects.create_superuser("pg-qi-rev")
        Profile.objects.create(user=staff, name="Staff")
        concept = Concept.objects.filter(version="demo-v1", subject="Physics").first()
        src = AcademicSource.objects.get(pk="orbit-demo")
        doc = ingest(
            staff,
            src,
            concept,
            code="pg-qi-ohm",
            title="PG Ohm",
            filename="ohm.md",
            data=b"# Ohm\n\nOhm's law states voltage V equals current I times resistance R.",
        )
        index_document(staff, doc)
        req = qi_service.generate_candidates(
            staff,
            "Demo",
            concept,
            learning_objective="Ohm voltage current",
            source=src,
        )
        cand = req.candidates.get()
        ready = Barrier(2, timeout=10)

        def decide(label):
            try:
                ready.wait()
                qi_service.review_candidate(reviewer, cand.pk, label, f"Note {label}")
                return "ok"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(decide, ("Rejected", "Eligible for import")))
        self.assertEqual(outcomes, ["ok", "ok"])
        cand.refresh_from_db()
        self.assertIn(cand.review_status, ("Rejected", "Eligible for import"))
        self.assertEqual(cand.events.count(), 3)  # generated + 2 serialized reviews

    def test_0002_to_0003_upgrade_preserves_prior_rows(self):
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA qi_upgrade_test")
            cursor.execute("SET search_path TO qi_upgrade_test")
            try:
                call_command("migrate", "contenttypes", verbosity=0)
                call_command("migrate", "auth", verbosity=0)
                call_command("migrate", "admin", verbosity=0)
                call_command("migrate", "sessions", verbosity=0)
                call_command("migrate", "study", "0011_coaching", verbosity=0)
                call_command("migrate", "intelligence", "0002_mentor", verbosity=0)
                user = User.objects.create_user("qi-upg-user")
                Profile.objects.create(user=user, name="Upgrade")
                src = AcademicSource.objects.get(pk="orbit-demo")
                call_command(
                    "migrate", "intelligence", "0003_question_intelligence", verbosity=0
                )
                self.assertTrue(User.objects.filter(pk=user.pk).exists())
                self.assertTrue(AcademicSource.objects.filter(pk=src.pk).exists())
                self.assertEqual(QuestionCandidate.objects.count(), 0)
                connection.check_constraints()
            finally:
                cursor.execute("RESET search_path")
                cursor.execute("DROP SCHEMA IF EXISTS qi_upgrade_test CASCADE")
