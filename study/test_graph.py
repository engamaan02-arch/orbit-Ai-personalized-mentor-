import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils.timezone import localdate

from .content import clone, decide
from .graph import Graph, compare
from .imports import commit
from .knowledge import Tree, investigate, profiles, summary
from .models import (
    AcademicSource,
    Attempt,
    Concept,
    Dependency,
    Profile,
    SyllabusVersion,
)
from .syllabus import load, parse
from .test_content import payload, sample

ROOT = Path("examples/syllabus")
ADMIN = "/admin/study/syllabusversion/inventory/"


def template():
    return parse("a.json", (ROOT / "template.json").read_bytes())


class Imports(TestCase):
    def test_csv_json_dry_retry(self):
        rows = parse("a.csv", (ROOT / "template.csv").read_bytes())
        self.assertEqual(rows, template())
        load(rows, "fixture", True)
        self.assertFalse(Concept.objects.exists())
        v, counts, _ = load(rows, "fixture")
        self.assertEqual(v.state, "Draft")
        self.assertEqual(counts["Concept"], 4)
        self.assertEqual(load(rows, "fixture")[2], "Already imported")
        rows[2]["name"] = "changed"
        with self.assertRaises(ValidationError):
            load(rows, "fixture")

    def test_row_validation(self):
        for i, patch in [
            (0, {"url": "bad"}),
            (1, {"parent": "p2"}),
            (2, {"code": "physics"}),
            (3, {"parent": "p2-t1"}),
            (4, {"subject": "Biology"}),
            (6, {"parent": "missing"}),
            (-1, {"target": "unresolved"}),
            (-1, {"kind": "Other"}),
        ]:
            rows = template()
            rows[i].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValidationError):
                load(rows, "fixture")
            self.assertFalse(SyllabusVersion.objects.exists())
        for i in [0, -1, 3]:
            rows = template()
            rows[i]["review"] = "Official"
            with self.assertRaises(ValidationError):
                parse("file.json", json.dumps(rows).encode())

    def test_rollback_cycle(self):
        rows = template()
        rows.append(rows[-1] | dict(source="p2-3", target="p2-2"))
        with self.assertRaisesMessage(ValidationError, "cycle"):
            load(rows, "fixture")
        self.assertFalse(Concept.objects.exists())

    def test_admin_and_student(self):
        staff = User.objects.create_superuser("staff")
        learner = User.objects.create_user("student")
        self.client.force_login(learner)
        self.assertEqual(self.client.get(ADMIN).status_code, 302)
        self.client.force_login(staff)
        r = self.client.post(
            ADMIN,
            {"file": SimpleUploadedFile("a.csv", (ROOT / "template.csv").read_bytes())},
        )
        self.assertContains(r, "Confirm draft import")
        self.assertFalse(SyllabusVersion.objects.exists())
        self.client.post(ADMIN, {"token": r.context["token"], "confirm": "yes"})
        v = SyllabusVersion.objects.get()
        self.assertContains(self.client.get(ADMIN, {"version": v.pk}), "0/4 concepts")
        self.client.force_login(learner)
        self.assertContains(self.client.get("/map/"), "No published map")
        self.assertEqual(self.client.get("/map/training-map/p2-1/").status_code, 404)
        v.state = "Official"
        with self.assertRaises(ValidationError):
            v.save()

    def test_full_dataset(self):
        call_command("seed_demo")
        v, c, _ = load(
            parse("a.json", (ROOT / "nmc-2026.json").read_bytes()), "fixture"
        )
        self.assertEqual((c["Subject"], c["Unit"], c["Concept"]), (3, 50, 265))
        self.assertEqual(Tree(v).mapping()["mapped"], c["Topic"])
        self.assertFalse(v.edges.exclude(review="Candidate").exists())
        self.assertEqual(Concept.objects.get(pk="ohm").version, "demo-v1")


class Knowledge(TestCase):
    def setUp(self):
        self.v = load(template(), "staff")[0]
        self.v.state = "Provisional"
        self.v.save()
        self.u = User.objects.create_user("learner")
        Profile.objects.create(user=self.u, name="Fixture")
        self.staff = User.objects.create_superuser("reviewer")
        self.client.force_login(self.u)
        self.tree = Tree(self.v)

    def test_hierarchy_and_edges(self):
        leaf = self.tree.concepts["p2-3"]
        self.assertEqual(len(self.tree.ancestors(leaf)), 4)
        self.assertEqual(len(list(self.tree.descendants())), 9)
        a = self.v.edges.get()
        with self.assertRaises(ValidationError):
            Dependency.objects.create(
                version=self.v,
                source=a.target,
                target=a.source,
                kind="Required",
                rationale="cycle",
            )
        for t in [a.source, a.target]:
            with self.assertRaises(ValidationError):
                Dependency.objects.create(
                    version=self.v,
                    source=a.source,
                    target=t,
                    kind="Required",
                    rationale="duplicate or self",
                )
        Dependency.objects.create(
            version=self.v,
            source=a.target,
            target=a.source,
            kind="Related",
            rationale="pair",
        )
        self.assertEqual(Graph.reviewed(self.v, self.tree.concepts).direct("p2-3"), [])
        a.review = "Reviewed"
        a.save()
        self.assertEqual(
            Graph.reviewed(self.v, self.tree.concepts).direct("p2-3"), ["p2-2"]
        )

    def test_graph(self):
        graph = Graph([("a", "b"), ("b", "c"), ("a", "d"), ("d", "c"), ("x", "y")])
        self.assertEqual(graph.prerequisites("c"), ["b", "d", "a"])
        self.assertEqual(graph.dependents("a"), ["b", "d", "c"])
        self.assertEqual(graph.path("a", "c"), ["a", "b", "c"])
        self.assertEqual(graph.subgraph("c").order(), ["a", "b", "d", "c"])
        self.assertEqual(graph.path("x", "a"), [])

    def test_comparison_requires_intent(self):
        rows = template()
        rows[0]["code"] = "later"
        rows[4]["name"] = "Renamed"
        with self.assertRaises(ValidationError):
            load(rows, "fixture")
        for r in rows:
            if r["type"] == "Concept":
                r["reuse"] = "yes"
        newer = load(rows, "fixture")[0]
        self.assertEqual(Concept.objects.count(), 4)
        self.assertIn("Renamed", [c for _, _, _, c in compare(self.v, newer)])
        self.assertEqual(newer.nodes.get(code="p2-3").concept_id, "p2-3")

    def approve(self, key, family, stem, purpose="Diagnostic"):
        row = sample(
            concept=key,
            code=family,
            family=family,
            stem=stem,
            purpose=purpose,
            prerequisites="p2-1",
            secondary="p2-4",
        )
        q = commit("item.json", payload(row), "tester").question_set.get()
        return decide(q.pk, self.staff, "Approved", "Disposable test reviewed")

    def test_learning_and_investigation(self):
        AcademicSource.objects.create(
            code="fixture",
            name="Synthetic",
            provider="Test",
            category="Original",
            reference="Test",
            syllabus="fixture",
            can_import=True,
            can_store=True,
            can_redistribute=True,
            verified=True,
            checked=localdate(),
        )
        self.v.edges.update(review="Reviewed")
        self.client.post("/workspace/", {"workspace": "Reviewed"})
        for i, t in enumerate(["Diagnostic", "Retest"]):
            q = self.approve(
                "p2-3",
                f"family-{i}",
                ["First synthetic prompt", "Different assessment item"][i],
                t,
            )
            issue = self.u.attempt_set.first()
            r = self.client.post(
                "/start/p2-3/",
                {
                    "item": q.pk,
                    "completed": "yes",
                    "issue": issue.mistake.pk if issue else "",
                },
            )
            a = Attempt.objects.get(question=q)
            self.client.post(r.url, {"revision": 0, "answer": a.option_order.index(0)})
        self.assertEqual(
            Attempt.objects.filter(correct=False, independent=True).count(), 2
        )
        data = profiles(self.tree, self.u, "Reviewed")
        report = summary(self.tree, data)
        self.assertEqual(report["coverage"]["independent"], 1)
        self.assertIn("p2-2", report["unknown"])
        self.assertEqual(profiles(self.tree, self.u, "Demo")["p2-3"]["activity"], 0)
        r = self.client.get("/map/training-map/p2-3/")
        self.assertContains(r, "suspected gap")
        self.assertContains(r, "No eligible approved check")
        self.assertContains(self.client.get("/map/"), "Not assessed")
        self.assertContains(self.client.get("/map/"), "Needs practice")
        probe = self.approve("p2-2", "probe", "Foundation check")
        data = profiles(self.tree, self.u, "Reviewed")
        self.assertEqual(
            investigate(self.tree, data, "p2-3", "Reviewed")["item"], probe.pk
        )
        revision = clone(q, concept=probe.concept)
        self.assertEqual(revision.version, 2)
        self.assertEqual(revision.prerequisites.get().pk, "p2-1")
        self.assertEqual(revision.secondary.get().pk, "p2-4")
        self.assertEqual(data["p2-4"]["independent"], 0)
        self.assertEqual(data["p2-1"]["independent"], 0)
        self.assertEqual(
            Attempt.objects.filter(question__concept_id="p2-3", correct=False).count(),
            2,
        )
        self.client.force_login(self.staff)
        self.assertContains(
            self.client.get(ADMIN, {"version": self.v.pk}), "2/4 concepts"
        )

    def test_coverage_and_query_bound(self):
        for url in ["/map/", "/map/training-map/p2-3/"]:
            with CaptureQueriesContext(connection) as queries:
                self.assertContains(self.client.get(url), "Not assessed")
            self.assertLess(len(queries), 20)

    def test_cross_subject(self):
        call_command("seed_demo")
        rows = parse("a.json", (ROOT / "nmc-2026.json").read_bytes())
        for row in rows:
            if row.get("concept") in self.tree.concepts:
                row["reuse"] = "yes"
        v = load(rows, "fixture")[0]
        edge = v.edges.get(kind="Cross-subject")
        self.assertNotEqual(edge.source.subject, edge.target.subject)
        edge.review = "Reviewed"
        edge.save()
        self.assertFalse(Graph.reviewed(v, Tree(v).concepts).direct(edge.target_id))

    def test_archiving_no_data_loss(self):
        n = self.tree.concepts["p2-3"]
        n.active = False
        n.save()
        self.assertNotIn(n.concept_id, Tree(self.v).concepts)
        self.assertTrue(Concept.objects.filter(pk=n.concept_id).exists())
        self.v.state = "Archived"
        self.v.save()
        self.assertEqual(self.client.get("/map/training-map/p2-2/").status_code, 404)

    def test_version_changes_and_multiple_placements(self):
        rows = template()
        rows[0]["code"] = "revision"
        rows[4].update(grade="12", description="new scope")
        rows = [r for r in rows if r.get("code") != "p2-4"]
        rows.append(rows[6] | dict(code="cross-placement", parent="p2-t2"))
        for row in rows:
            if row["type"] == "Concept":
                row["reuse"] = "yes"
        newer = load(rows, "fixture")[0]
        changes = {code: change for code, _, _, change in compare(self.v, newer)}
        self.assertEqual(changes["p2-4"], "Removed")
        self.assertEqual(changes["cross-placement"], "Added")
        self.assertEqual(changes["p2-1"], "Unchanged")
        self.assertIn("Description", changes["p2-t1"])
        self.assertIn("Class", changes["p2-t1"])
        self.assertEqual(len(Tree(newer).concepts), 3)
        self.assertTrue(self.v.nodes.filter(code="p2-4").exists())

    def test_query_growth(self):
        from .graph_benchmark import fixture

        costs = []
        for size in (12, 120):
            v = load(fixture(size), "fixture")[0]
            v.state = "Provisional"
            v.save()
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(
                    self.client.get("/map/", {"version": v.pk}).status_code, 200
                )
                self.assertEqual(
                    self.client.get(f"/map/{v.pk}/b{size}-0-0/").status_code, 200
                )
            costs.append(len(queries))
        self.assertEqual(*costs)

    def test_review_history_and_dispute(self):
        edge = self.v.edges.get()
        base = "/admin/study/dependency/"
        url = f"{base}{edge.pk}/change/"
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.staff)
        row = dict(
            source=edge.source_id,
            target=edge.target_id,
            priority=edge.priority,
            version=self.v.pk,
            rationale=edge.rationale,
            review="Candidate",
            kind=edge.kind,
        )
        self.assertContains(self.client.get(url), "Syllabus provenance")
        self.assertContains(
            self.client.post(url, row | dict(review="Rejected")),
            "Document this decision",
        )
        self.assertEqual(
            self.client.post(
                url, row | dict(dispute="on", review_note="Check direction")
            ).status_code,
            302,
        )
        self.assertEqual(
            self.client.get(base + "?disputed=yes").context["cl"].result_count, 1
        )
        self.assertEqual(
            self.client.post(
                url, row | dict(review="Rejected", review_note="Redundant link")
            ).status_code,
            302,
        )
        self.assertEqual(
            self.client.get(base + "?disputed=yes").context["cl"].result_count, 0
        )
        history = self.client.get(f"{base}{edge.pk}/history/")
        self.assertContains(history, "Check direction")
        self.assertContains(history, "Redundant link")
        n = self.tree.concepts["p2-1"]
        self.assertContains(
            self.client.get(f"/admin/study/syllabusnode/{n.pk}/change/"), "Review note"
        )

    def test_candidate_cannot_trigger_investigation(self):
        data = profiles(self.tree, self.u, "Reviewed")
        data["p2-3"]["misses"] = 2
        self.assertIsNone(investigate(self.tree, data, "p2-3", "Reviewed")["candidate"])
        self.client.post("/workspace/", {"workspace": "Reviewed"})
        response = self.client.get("/map/training-map/p2-3/")
        self.assertContains(response, "No approved questions available")
        self.assertContains(response, "No independent checks")
        self.assertNotContains(response, "0% mastery")
