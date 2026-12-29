"""Exercise a real forward migration on a private, in-memory SQLite connection."""

import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase


class Upgrade(SimpleTestCase):
    def test_0001_to_current(self):
        subprocess.run(
            [sys.executable, "-m", "study.test_upgrade"],
            check=True,
            cwd=Path(__file__).resolve().parents[1],
            env={**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings"},
        )


def rehearsal():
    import django

    from config.disposable import use_memory

    use_memory()
    django.setup()
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    from django.utils.timezone import now

    assert connection.settings_dict["NAME"] == ":memory:"
    executor = MigrationExecutor(connection)
    target = [
        ("study", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]
    executor.migrate(target)
    db = executor.loader.project_state(target).apps
    user = db.get_model("auth", "User").objects.create(username="migration-test")
    concept = db.get_model("study", "Concept").objects.create(code="legacy")

    def attempt(n):
        q = db.get_model("study", "Question").objects.create(
            concept=concept,
            family=str(n),
            stem=str(n),
            key=1,
            options=["a", "b", "c", "d"],
            purpose=["Diagnostic", "Retest", "Retention"][n],
            state="Demo",
        )
        return db.get_model("study", "Attempt").objects.create(
            user=user,
            question=q,
            family=q.family,
            answer=0,
            submitted=now(),
            correct=False,
        )

    origin, retest, retention = [attempt(i) for i in range(3)]
    old = db.get_model("study", "Mistake").objects.create(
        origin=origin,
        retest=retest,
        retention=retention,
        note="fixture",
        status="Reopened",
    )
    executor = MigrationExecutor(connection)
    version4 = [
        ("study", "0004_dailyavailability"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]
    executor.migrate(version4)
    db = executor.loader.project_state(version4).apps
    db.get_model("study", "DailyAvailability").objects.create(
        user_id=user.pk, date=now().date(), minutes=0
    )
    db.get_model("study", "Attempt").objects.filter(pk=origin.pk).update(
        option_order=[3, 2, 1, 0]
    )
    executor = MigrationExecutor(connection)
    version5 = [("study", "0005_content"), version4[1]]
    executor.migrate(version5)
    db = executor.loader.project_state(version5).apps
    qs = db.get_model("study", "Question")
    replacement = qs.objects.create(
        code="revision",
        concept_id=concept.pk,
        version=2,
        options=["a", "b", "c", "d"],
        key=0,
    )
    operation = db.get_model("study", "Correction").objects.create(
        original_id=origin.question_id,
        replacement_id=replacement.pk,
        reason="fixture",
        actor="fixture",
    )
    db.get_model("study", "GradeChange").objects.create(
        operation=operation,
        attempt_id=origin.pk,
        before={"correct": False},
        after={"correct": True},
    )

    def snapshot():
        return {
            model._meta.label: list(model.objects.order_by("pk").values())
            for model in db.get_models()
            if model._meta.app_label in ("study", "auth")
        }

    before = snapshot()
    executor = MigrationExecutor(connection)
    version6 = [("study", "0006_knowledge_graph"), version4[1]]
    executor.migrate(version6)
    assert before == snapshot()
    db = executor.loader.project_state(version6).apps
    db.get_model("study", "Profile").objects.create(user_id=user.pk, name="Fixture")
    before = snapshot()
    executor = MigrationExecutor(connection)
    version8 = [("study", "0008_paused_attempt"), version4[1]]
    executor.migrate(version8)
    assert before == snapshot()
    db = executor.loader.project_state(version8).apps
    session = db.get_model("study", "DiagnosticSession").objects.create(
        user_id=user.pk,
        workspace="Demo",
        state="Finished",
        ended=now(),
        config={"policy": "synthetic"},
        snapshot={"evidence": [origin.pk]},
    )
    db.get_model("study", "DiagnosticItem").objects.create(
        session=session,
        attempt_id=origin.pk,
        stage=1,
        position=1,
        selection={"reason": "fixture"},
        original={"correct": False},
        seconds=12.5,
    )
    version9 = [("study", "0009_learning_history"), version4[1]]
    executor = MigrationExecutor(connection)
    executor.migrate(version9)
    db = executor.loader.project_state(version9).apps
    db.get_model("study", "LearningEvent").objects.create(
        attempt_id=origin.pk,
        event="submission",
        policy="fixture",
        before={},
        after={"state": "Learning"},
    )
    version10 = [("study", "0010_adaptive_planner"), version4[1]]
    previous = snapshot()
    executor = MigrationExecutor(connection)
    executor.migrate(version10)
    assert previous == snapshot()
    db = executor.loader.project_state(version10).apps
    db.get_model("study", "StudyPlan").objects.create(
        user_id=user.pk,
        workspace="Demo",
        day=now().date(),
        generation=1,
        policy="planning-v1",
        snapshot={"fixture": True},
        reason="Fixture",
    )
    before = snapshot()
    import sqlite3
    from contextlib import closing

    original = connection.connection
    with closing(sqlite3.connect(":memory:")) as backup:
        original.backup(backup)
        restored = connection.get_new_connection(connection.get_connection_params())
        backup.backup(restored)
        for handle in (original, backup, restored):
            assert handle.execute("pragma integrity_check").fetchall() == [("ok",)]
            assert not handle.execute("pragma foreign_key_check").fetchall()
    connection.connection = restored
    connection.init_connection_state()
    assert snapshot() == before
    executor = MigrationExecutor(connection)
    targets = executor.loader.graph.leaf_nodes()
    assert [
        (m.name, back)
        for m, back in executor.migration_plan(targets)
        if m.app_label == "study"
    ] == [
        ("0011_coaching", False),
        ("0012_journey_auth", False),
        ("0013_private_preview", False),
        ("0014_student_journey_v2", False),
        ("0015_mock_engine", False),
    ]
    executor.migrate(targets)
    assert before == snapshot()
    assert restored.execute("pragma integrity_check").fetchall() == [("ok",)]
    assert not original.execute(
        "select 1 from django_migrations where name='0011_coaching'"
    ).fetchall()
    assert not original.execute(
        "select 1 from django_migrations where name='0014_student_journey_v2'"
    ).fetchall()
    original.close()
    assert connection.cursor().execute("PRAGMA foreign_key_check").fetchall() == []
    from study.models import (
        AccountSecurity,
        Attempt,
        BaselineReportSnapshot,
        Mistake,
        PreviousNeetAttempt,
        Question,
        StudentOnboarding,
    )

    assert AccountSecurity.objects.count() == 0
    assert StudentOnboarding.objects.count() == 0
    assert PreviousNeetAttempt.objects.count() == 0
    assert BaselineReportSnapshot.objects.count() == 0

    assert (
        Attempt.objects.get(pk=origin.pk).user.dailyavailability_set.get().minutes == 0
    )
    assert Question.objects.filter(demo=True, reference_id="orbit-demo").count() == 3
    assert Question.objects.values("code").distinct().count() == 4
    issue = Mistake.objects.get(pk=old.pk)
    assert issue.legacy["retest_id"] == issue.retest_id == retest.pk
    assert issue.legacy["retention_id"] == issue.retention_id == retention.pk
    assert issue.legacy["note"] == "fixture" and issue.legacy["status"] == "Reopened"
    assert Attempt.objects.count() == 3
    assert all(
        a.target_id is None
        and a.option_order == ([3, 2, 1, 0] if a.pk == origin.pk else [0, 1, 2, 3])
        and a.answer == 0
        and a.correct is False
        for a in Attempt.objects.all()
    )
    assert not Question.objects.filter(shuffle_safe=True).exists()
    call_command("seed_demo")
    call_command("seed_demo")
    assert (
        Question.objects.filter(shuffle_safe=True).count() == 24
        and Question.objects.count() == 28
    )


if __name__ == "__main__":
    rehearsal()
