from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import monotonic

from django.contrib.auth.models import User
from django.db import connection, connections
from django.test import TransactionTestCase, override_settings

from study.postgres_checks import local_only

from .gateway import dispatch, finish, limits, reserve
from .models import Gate, Usage
from .providers import GEMINI, GROQ, TEXT, Failure, Reply
from .rehearsal import rehearse


@override_settings(
    ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_LIMITS={"daily": 1}
)
class Parallel(TransactionTestCase):
    def setUp(self):
        local_only()

    def test_reserved_once(self):
        user = User.objects.create_user("quota-race")
        ready = Barrier(2, timeout=10)

        def attempt(_):
            try:
                ready.wait()
                dispatch(
                    user,
                    "Demo",
                    "explain",
                    "text",
                    {"evidence": [{"quote": "x"}]},
                    (TEXT,),
                )
                return "ok"
            except Failure as exc:
                return exc.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(attempt, range(2)), ["ok", "quota"])
        self.assertEqual(Usage.objects.filter(charged=True).count(), 1)

    def test_concurrent_finalizers_change_the_circuit_once(self):
        user = User.objects.create_user("settlement-race")
        rules = limits()
        row = reserve(user, "Demo", TEXT, "explain", 1, 0, rules)
        ready = Barrier(2, timeout=10)

        def finalize(_):
            try:
                ready.wait()
                finish(row, "unsupported", monotonic(), rules, Reply("bad", 100, 50))
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(finalize, range(2)))
        settled = Usage.objects.get()
        self.assertEqual(settled.status, "unsupported")
        self.assertEqual(settled.reported_output, 50)
        self.assertEqual(Gate.objects.get().circuits[TEXT.provider]["failures"], 1)

    def test_global_reservation_is_shared_across_external_models(self):
        user = User.objects.create_user("two-provider-race")
        ready = Barrier(2, timeout=10)
        rules = limits()

        def attempt(model):
            try:
                ready.wait()
                row = reserve(user, "Demo", model, "summary", 50, 0, rules)
                return row.status
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(
                pool.map(attempt, (GROQ, GEMINI)), ["reserved", "quota"]
            )
        self.assertEqual(Usage.objects.filter(charged=True).count(), 1)
        self.assertFalse(Usage.objects.filter(cost_inr__isnull=False).exists())

    def test_upgrade(self):
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA ai_fixture_test")
            cursor.execute("SET search_path TO ai_fixture_test")
            try:
                rehearse()
            finally:
                cursor.execute("RESET search_path")
