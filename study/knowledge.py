"""Workspace-scoped read models. No grade or readiness predictions."""

from collections import Counter, defaultdict

from django.db.models import Count, Q
from django.utils.timezone import now

from .content import inventory
from .engine import queue
from .graph import Graph


class Tree:
    def __init__(self, version):
        self.version = version
        self.nodes = {}
        self.children = defaultdict(list)
        self.concepts = {}
        for n in version.nodes.filter(active=True).exclude(review="Rejected"):
            self.nodes[n.pk] = n
            self.children[n.parent_id].append(n)
        self.visible = set()

        def visit(pk):
            for n in self.children[pk]:
                self.visible.add(n.pk)
                if n.concept_id:
                    self.concepts.setdefault(n.concept_id, n)
                visit(n.pk)

        visit(None)
        self.nodes = {k: n for k, n in self.nodes.items() if k in self.visible}

    def ancestors(self, n):
        path = []
        while n.parent_id:
            n = self.nodes[n.parent_id]
            path.append(n)
        return path[::-1]

    def descendants(self, n=None):
        for child in self.children[n.pk if n else None]:
            yield child
            yield from self.descendants(child)

    def coverage(self, profiles, rows=None):
        keys = {
            n.concept_id
            for n in (self.nodes.values() if rows is None else rows)
            if n.concept_id
        }
        metrics = Counter(
            total=len(keys), unassessed=0, demonstrated=0, verified=0, reopened=0
        )
        for key in keys:
            for field in (
                "independent",
                "activity",
                "inventory",
                "approved",
                "retention",
                "open",
                "due",
            ):
                metrics[field] += bool(profiles[key][field])
            learning = profiles[key]["learning"]
            metrics["unassessed"] += not learning["independent"]
            metrics["demonstrated"] += learning["sufficient"]
            metrics["verified"] += learning["retained"]
            metrics["reopened"] += learning["reopened"]
            metrics["correct"] += profiles[key]["correct"]
            metrics["responses"] += profiles[key]["independent"]
        return dict(metrics)

    def mapping(self):
        units = [n for n in self.nodes.values() if n.kind == "Unit"]
        topics = [n for n in self.nodes.values() if n.kind == "Topic"]
        return dict(
            units=sum(bool(n.citation) for n in units),
            expected=self.version.expected_units,
            reviewed=sum(n.review == "Reviewed" for n in units),
            topics=len(topics),
            mapped=sum(bool(self.children[t.pk]) for t in topics),
            concepts=len(self.concepts),
        )


def supply(mode, user=None):
    return dict(
        inventory(mode, user)
        .values("concept_id")
        .annotate(n=Count("family", distinct=True))
        .values_list("concept_id", "n")
    )


def profiles(tree, user, mode, *, queue_rows=None):
    rows = defaultdict(list)
    for item in queue(user, mode) if queue_rows is None else queue_rows:
        rows[item["concept"].pk].append(item)
    bank = supply(mode, user)
    approved = bank if mode == "Reviewed" else supply("Reviewed", user)
    history = defaultdict(list)
    for a in (
        user.attempt_set.filter(workspace=mode, submitted__isnull=False, invalid=False)
        .exclude(diagnostic_item__session__ended=None, diagnostic_item__isnull=False)
        .select_related("question", "effective", "diagnostic_item")
        .order_by("-submitted", "-id")
    ):
        history[a.question.concept_id].append(a)
    from .mastery import eligible, evidence, policy, replay

    p = policy()
    at = now()
    valid_ids = {
        key
        for key, node in tree.concepts.items()
        if mode in ("Demo", "Preview")
        or all(x.review == "Reviewed" for x in tree.ancestors(node) + [node])
    }
    allowed = set(
        eligible(mode, tree.version, valid_ids)
        .filter(pk__in={a.current.pk for group in history.values() for a in group})
        .values_list("pk", flat=True)
    )
    result = {}
    for key, n in tree.concepts.items():
        items = history[key]
        # Raw checks from other syllabus versions remain historical activity.
        if mode not in ("Demo", "Preview"):
            items = [
                a
                for a in items
                if a.current.syllabus != tree.version.pk or a.current.pk in allowed
            ]
        direct = [a for a in items if a.independent]
        guided = [
            a for a in items if a.question.purpose == "Guided" and a.answer is not None
        ]
        choices = rows[key]
        row = choices[0] if choices else {}
        issues = [
            r["issue"]
            for r in choices
            if r["issue"] and r["issue"].status != "Resolved"
        ]
        status = row.get("status", "Not assessed")
        if not items:
            status = "Not assessed"
        elif any(i.status == "Reopened" for i in issues):
            status = "Reopened weakness"
        elif not direct and not issues:
            status = "Insufficient evidence"
        learning = replay(
            [evidence(a) for a in reversed(items) if a.current.pk in allowed], p, at
        )
        last = next((a for a in items if a.question.purpose == "Retest"), None)

        result[key] = dict(
            code=key,
            name=n.name,
            status=status,
            activity=len(items),
            independent=len(direct),
            correct=sum(bool(a.correct) for a in direct),
            guided=len(guided),
            assisted_correct=sum(bool(a.correct) for a in guided),
            families=len({a.family for a in direct}),
            latest=items[0].submitted if items else None,
            open=len(issues),
            interventions=[(i.pk, i.status) for i in issues],
            learning=learning,
            retention=learning["passed"] + learning["failed"],
            retained=learning["passed"],
            due=learning["ready"],
            next_check=learning["due"],
            retest=(
                ("Passed" if last.correct and last.independent else "Unconfirmed")
                if last
                else "None"
            ),
            inventory=bank.get(key, 0),
            approved=approved.get(key, 0),
            misses=sum(a.correct is False for a in direct[:2]),
            evidence="None"
            if not direct
            else "One independent family"
            if len(direct) == 1
            else "Multiple independent families",
            recent=[
                (a.pk, a.question.purpose, a.submitted, a.correct) for a in items[:5]
            ],
            action=row.get("reason"),
            item=row["question"].pk if row.get("question") else None,
        )
    return result


def investigate(tree, data, target, mode):
    info = data[target]
    result = dict(
        target=target,
        reason=info["action"] or "Collect independent evidence.",
        candidate=None,
    )
    if mode != "Reviewed":
        result["reason"] = "Prerequisite investigations use Reviewed practice only."
        return result
    if info["misses"] < 2:
        return result
    graph = Graph.reviewed(tree.version, tree.concepts)
    priorities = {
        a: p
        for a, p in tree.version.edges.filter(
            target_id=target, kind="Required", review="Reviewed"
        ).values_list("source_id", "priority")
    }
    gaps = [
        k
        for k in graph.direct(target)
        if not data[k]["independent"]
        or data[k]["misses"] == 2
        or (
            data[k]["open"]
            and data[k]["misses"]
            and data[k]["status"] in ("Needs practice", "Reopened weakness")
        )
    ]
    if not gaps:
        result["reason"] = (
            "No unresolved reviewed prerequisite found. Investigate the target directly."
        )
        return result
    key = min(gaps, key=lambda k: (not data[k]["item"], priorities[k], k))
    candidate = data[key]
    result.update(
        candidate=key,
        path=graph.path(key, target),
        item=candidate["item"],
        reason="Two recent independent misses. "
        + (
            "No independent evidence"
            if not candidate["independent"]
            else "An unresolved error"
        )
        + " on a reviewed prerequisite warrants one check. This is a suspected gap, not a confirmed cause. Reassess the original target afterwards.",
    )
    if not candidate["item"]:
        result["reason"] += (
            " No eligible approved check available. Review the underlying idea first."
        )
    return result


def summary(tree, data):
    return {
        label: [k for k, p in data.items() if test(p)]
        for label, test in {
            "unknown": lambda p: not p["independent"],
            "weak_candidates": lambda p: p["open"] and p["misses"],
            "due": lambda p: p["due"],
            "gaps": lambda p: not p["inventory"],
        }.items()
    } | {"coverage": tree.coverage(data), "source": tree.version.url}


def context(tree, data, key, mode):
    links = []
    for e in (
        tree.version.edges.filter(Q(source_id=key) | Q(target_id=key))
        .exclude(review="Rejected")
        .order_by("priority", "pk")
    ):
        other = e.source_id if key == e.target_id else e.target_id
        if other in tree.concepts:
            links.append(
                dict(
                    direction="Incoming" if key == e.target_id else "Outgoing",
                    kind=e.kind,
                    other=other,
                    name=data[other]["name"],
                    review=e.review,
                    rationale=e.rationale,
                )
            )
    return dict(
        profile=data[key],
        links=links,
        investigation=investigate(tree, data, key, mode),
        source=tree.version.url,
        resources=[
            n.resource
            for n in tree.nodes.values()
            if n.concept_id == key and n.review == "Reviewed" and n.resource
        ],
    )
