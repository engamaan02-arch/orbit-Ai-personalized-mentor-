"""Single local run. Synthetic rows stay in a fresh in-memory database."""

import os
from time import perf_counter

import django
from django.conf import settings


def fixture(size):
    rows = [
        dict(
            type="Version",
            code=f"bench-{size}",
            title="Synthetic",
            organization="Fixture",
            url="https://example.org",
            year=2026,
        )
    ]
    for j, subject in enumerate(("Physics", "Chemistry", "Biology")):
        root = f"b{size}-{j}"

        def node(t, code, parent=None, **kw):
            row = dict(type=t, code=code, subject=subject, name=code, **kw)
            if parent:
                row["parent"] = parent
            rows.append(row)

        node("Subject", root)
        for i in range(len(range(j, size, 3))):
            unit = f"{root}-u{i // 32}"
            topic = f"{root}-t{i // 8}"
            if i % 32 == 0:
                node("Unit", unit, root)
                node("Chapter", unit + "-ch", unit)
            if i % 8 == 0:
                node("Topic", topic, unit + "-ch")
            key = f"{root}-{i}"
            node("Concept", key, topic, description="Fixture only", concept=key)
            for step in (1, 4):
                if i >= step:
                    rows.append(
                        dict(
                            type="Edge",
                            kind="Required",
                            source=f"{root}-{i - step}",
                            target=key,
                            rationale="Synthetic branch",
                        )
                    )
    return rows


def run():
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"]["NAME"] = ":memory:"
    django.setup()
    from django.contrib.auth.models import User
    from django.core.exceptions import ValidationError
    from django.core.management import call_command
    from django.db import connection
    from django.test import Client
    from django.test.utils import CaptureQueriesContext

    from .graph import Graph
    from .knowledge import Tree, profiles
    from .syllabus import load

    assert connection.settings_dict["NAME"] == ":memory:"
    call_command("migrate", verbosity=0)
    c = Client(HTTP_HOST="127.0.0.1")
    u = User.objects.create_user("synthetic")
    c.force_login(u)
    for size in (100, 500, 1000):
        rows = fixture(size)
        start = perf_counter()
        v = load(rows, "benchmark")[0]

        def elapsed():
            return round((perf_counter() - start) * 1000, 2)

        results = dict(size=size, import_ms=elapsed())
        v.state = "Provisional"
        v.save()
        v.edges.update(review="Reviewed")
        start = perf_counter()
        tree = Tree(v)
        assert tree.coverage(profiles(tree, u, "Reviewed"))["total"] == size
        results["aggregate_ms"] = elapsed()
        graph = Graph.reviewed(v, tree.concepts)
        start = perf_counter()
        graph.subgraph(f"b{size}-0-{(size - 1) // 3}").order()
        results["traverse_ms"] = elapsed()
        start = perf_counter()
        graph.forward[f"b{size}-0-1"].add(f"b{size}-0-0")
        graph.reverse[f"b{size}-0-0"].add(f"b{size}-0-1")
        try:
            graph.order()
        except ValidationError:
            results["cycle_rejected_ms"] = elapsed()
        else:
            raise AssertionError("Cycle accepted")
        for label, url in [
            ("map", f"/map/?version={v.pk}"),
            ("detail", f"/map/{v.pk}/b{size}-0-5/"),
        ]:
            start = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                response = c.get(url)
                assert response.status_code == 200
            results[label] = (len(queries), elapsed())
        print(results)


if __name__ == "__main__":
    run()
