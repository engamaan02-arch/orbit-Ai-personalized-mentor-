from datetime import UTC, datetime

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from .models import Enrollment, StudyPlan


class Portability(TestCase):
    def test_json_and_midnight(self):
        user = User.objects.create_user("boundary")
        instant = datetime(2026, 12, 31, 18, 30, 0, 123456, tzinfo=UTC)
        snapshot = {"answers": [2, 0, None, False], "label": "जनवरी", "missing": None}
        plan = StudyPlan.objects.create(
            user=user,
            day=timezone.localdate(instant),
            generation=1,
            workspace="Demo",
            snapshot=snapshot,
            policy="one",
            reason="fixture",
        )
        StudyPlan.objects.filter(pk=plan.pk).update(created=instant)
        stored = StudyPlan.objects.get(
            created__date="2027-01-01", snapshot__answers__0=2, snapshot__missing=None
        )
        self.assertEqual(stored.created, instant)
        self.assertEqual(stored.snapshot, snapshot)
        self.assertEqual(stored.day.isoformat(), "2027-01-01")

    def test_exact_case_and_rollback(self):
        user = User.objects.create_user("rollback")
        values = dict(
            user=user,
            provider="Provider",
            workspace="Demo",
            category="Online",
            batch="Batch",
            subjects="Physics",
        )
        Enrollment.objects.create(**values)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Enrollment.objects.create(**(values | dict(batch="Second")))
            Enrollment.objects.create(**values)
        self.assertFalse(Enrollment.objects.filter(batch="Second").exists())
        self.assertFalse(Enrollment.objects.filter(provider="provider").exists())
        self.assertEqual(
            Enrollment.objects.filter(provider__iexact="provider").count(), 1
        )
