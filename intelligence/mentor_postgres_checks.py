"""PostgreSQL concurrency and 0001 -> 0002 migration rehearsal for Phase 5B."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection, connections
from django.test import TransactionTestCase

from study.models import AcademicSource, Concept, Profile
from study.postgres_checks import local_only

from . import mentor_memory
from .models import MentorTurn


class MentorPostgresChecks(TransactionTestCase):
    def setUp(self):
        local_only()

    def _base_user(self, name):
        user = User.objects.create_user(name)
        Profile.objects.create(user=user, name=name)
        return user

    def test_concurrent_idempotent_append(self):
        user = self._base_user("pg-mentor-idem")
        session = mentor_memory.create_session(user, "Demo", mode="doubt")
        ready = Barrier(2, timeout=10)
        result = {
            "status": "ok",
            "explanation": "Grounded explanation",
            "evidence_available": False,
            "citations": [],
            "proposed_actions": [],
            "model": "offline/extract/1/0",
        }

        def submit(_):
            try:
                ready.wait()
                turn, created = mentor_memory.append_exchange(
                    session,
                    user,
                    "Demo",
                    student_text="What is voltage?",
                    mode="doubt",
                    language="English",
                    mentor_result=result,
                    request_id="same-req-1",
                )
                return turn.pk, created
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(submit, range(2)))
        self.assertEqual(outcomes[0][0], outcomes[1][0])
        self.assertCountEqual([c for _, c in outcomes], [True, False])
        self.assertEqual(MentorTurn.objects.filter(session=session).count(), 2)

    def test_concurrent_distinct_turns_ordered(self):
        user = self._base_user("pg-mentor-seq")
        session = mentor_memory.create_session(user, "Demo", mode="learn_basics")
        ready = Barrier(2, timeout=10)
        result = {
            "status": "ok",
            "explanation": "Grounded explanation",
            "evidence_available": False,
            "citations": [],
            "proposed_actions": [],
            "model": "offline/extract/1/0",
        }

        def submit(idx):
            try:
                ready.wait()
                mentor_memory.append_exchange(
                    session,
                    user,
                    "Demo",
                    student_text=f"Question {idx}",
                    mode="learn_basics",
                    language="English",
                    mentor_result=result,
                    request_id=f"uniq-{idx}",
                )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(submit, range(2)))
        positions = list(
            MentorTurn.objects.filter(session=session)
            .order_by("position")
            .values_list("position", flat=True)
        )
        self.assertEqual(positions, [1, 2, 3, 4])

    def test_0001_to_0002_upgrade_preserves_prior_rows(self):
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA mentor_upgrade_test")
            cursor.execute("SET search_path TO mentor_upgrade_test")
            try:
                call_command("migrate", "auth", verbosity=0)
                call_command("migrate", "study", "0011_coaching", verbosity=0)
                call_command("migrate", "intelligence", "0001_foundation", verbosity=0)
                user = User.objects.create_user("upgrade-student")
                Profile.objects.create(user=user, name="Upgrade")
                src = AcademicSource.objects.get(pk="orbit-demo")
                concept = Concept.objects.create(
                    code="upg-c1",
                    subject="Physics",
                    chapter="Electricity",
                    name="Ohm",
                    version="demo-v1",
                    task="Check Ohm",
                )
                call_command("migrate", "intelligence", "0002_mentor", verbosity=0)
                self.assertTrue(User.objects.filter(pk=user.pk).exists())
                self.assertTrue(AcademicSource.objects.filter(pk=src.pk).exists())
                self.assertTrue(Concept.objects.filter(pk=concept.pk).exists())
                self.assertEqual(MentorTurn.objects.count(), 0)
                connection.check_constraints()
            finally:
                cursor.execute("RESET search_path")
                cursor.execute("DROP SCHEMA IF EXISTS mentor_upgrade_test CASCADE")
