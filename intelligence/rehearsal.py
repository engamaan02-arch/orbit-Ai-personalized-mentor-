"""Forward-only rehearsal on a fresh in-memory DB or private lab test schema."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def rehearse():
    from django.core.management import call_command
    from django.db import connection, transaction
    from django.db.migrations.executor import MigrationExecutor

    from study.postgres_fixture import snapshot

    if connection.vendor == "postgresql":
        from study.postgres_checks import local_only

        local_only()
        with connection.cursor() as c:
            c.execute("SELECT current_schema()")
            assert c.fetchone() == ("ai_fixture_test",)
    else:
        assert connection.settings_dict["NAME"] == ":memory:"
    assert not connection.introspection.table_names()
    executor = MigrationExecutor(connection)
    executor.migrate(
        [x for x in executor.loader.graph.leaf_nodes() if x[0] != "intelligence"]
    )
    with TemporaryDirectory() as tmp:
        src = Path(tmp) / "synthetic.json"
        subprocess.run(
            [sys.executable, "-m", "study.postgres_fixture", str(src)], check=True
        )
        with transaction.atomic():
            call_command("loaddata", str(src), verbosity=0)
    before = snapshot()
    assert before
    tables = set(connection.introspection.table_names())
    executor = MigrationExecutor(connection)
    targets = executor.loader.graph.leaf_nodes()
    plan = executor.migration_plan(targets)
    assert [(m.app_label, m.name, back) for m, back in plan] == [
        ("intelligence", "0001_foundation", False),
        ("intelligence", "0002_mentor", False),
        ("intelligence", "0003_question_intelligence", False),
    ]
    executor.migrate(targets)
    connection.check_constraints()
    assert snapshot() == before
    added = set(connection.introspection.table_names()) - tables
    assert len(added) == 15 and all(t.startswith("intelligence_") for t in added)
    print(
        connection.vendor,
        "unchanged synthetic rows",
        len(before),
        "added tables",
        len(added),
    )


if __name__ == "__main__":
    import django

    from config.disposable import use_memory

    use_memory()
    django.setup()
    rehearse()
