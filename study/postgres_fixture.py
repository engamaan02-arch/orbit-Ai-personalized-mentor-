"""Synthetic-only transfer source. No database or input file selector."""

import json
import secrets
from datetime import datetime
from pathlib import Path

from django.core.serializers.json import DjangoJSONEncoder


class ExactTimestamp(DjangoJSONEncoder):
    def default(self, value):
        if isinstance(value, datetime):
            return value.isoformat(timespec="microseconds")
        return super().default(value)


def snapshot():
    from django.apps import apps
    from django.contrib.auth.models import User
    from django.core import serializers

    models = [User, *apps.get_app_config("study").get_models()]
    return json.loads(
        serializers.serialize(
            "json",
            (obj for model in models for obj in model.objects.order_by("pk")),
            cls=ExactTimestamp,
            allow_nan=False,
        )
    )


def create(path):
    import django

    from config.disposable import use_memory

    use_memory()
    django.setup()
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection, transaction
    from django.utils import timezone

    from . import planner, regrade
    from .engine import grade
    from .mastery_benchmark import dataset
    from .models import (
        Attempt,
        DiagnosticItem,
        DiagnosticSession,
        Enrollment,
        PlannedWork,
        Profile,
        Question,
        StudyPlan,
    )
    from .test_coaching import row, upload
    from .test_planner import AT

    call_command("migrate", verbosity=0)
    call_command("seed_demo")
    with transaction.atomic():
        student, _, inventory = dataset(6)
        student.set_password("synthetic-fixture-only")
        student.save()
        question = inventory[2]
        question.prerequisites.add(inventory[3].concept_id)
        question.secondary.add(inventory[6].concept_id)
        attempt = Attempt.objects.create(
            user=student,
            workspace="Reviewed",
            question=question,
            family=question.family,
            answer=question.key,
        )
        grade(attempt)
        course = Enrollment.objects.create(
            user=student,
            workspace="Reviewed",
            provider="Fixture",
            category="Online",
            batch="Example",
            subjects="Physics",
        )
        upload(course, row())
        data = planner.build(student, "Reviewed", at=AT)
        plan = StudyPlan.objects.create(
            user=student,
            workspace="Reviewed",
            day=AT.date(),
            generation=1,
            policy=data["policy"],
            snapshot=data,
            reason="Rehearsal",
        )
        PlannedWork.objects.create(
            user=student,
            workspace="Reviewed",
            key="sample",
            attempt=attempt,
            events=[{"plan": plan.pk, "attempt": attempt.pk}],
        )
        demo = User.objects.create_user("demo-fixture")
        Profile.objects.create(user=demo, name="Demo")
        q = Question.objects.get(family="demo-ohm-0")
        a = Attempt.objects.create(
            user=demo, question=q, family=q.family, answer=(q.key + 1) % 4
        )
        grade(a)
        session = DiagnosticSession.objects.create(
            user=demo,
            workspace="Demo",
            state="Finished",
            config={"review_days": 3},
            ended=timezone.now(),
            snapshot={"results": [False, None]},
        )
        DiagnosticItem.objects.create(
            session=session,
            attempt=a,
            stage=1,
            position=1,
            selection={"reason": "fixture"},
            original={"correct": False},
            seconds=12.375,
        )
        reviewer = User.objects.create_superuser(
            "fixture-reviewer", password=secrets.token_urlsafe()
        )
        token = regrade.preview(q, a.answer)[1]
        regrade.correct(q.pk, reviewer, a.answer, "Synthetic", "Fixture", token, True)
    with connection.cursor() as cur:
        cur.execute("PRAGMA integrity_check")
        if cur.fetchall() != [("ok",)]:
            raise RuntimeError("Source integrity check failed")
        cur.execute("PRAGMA foreign_key_check")
        if cur.fetchall():
            raise RuntimeError("Source foreign keys failed")
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(snapshot(), stream, allow_nan=False)


if __name__ == "__main__":
    import sys

    create(sys.argv[1])
