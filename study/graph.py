"""Bounded version snapshots. Only reviewed Required edges drive investigation."""

from collections import defaultdict, deque
from heapq import heapify, heappop, heappush

from django.core.exceptions import ValidationError


class Graph:
    def __init__(self, pairs=(), nodes=()):
        self.forward = defaultdict(set)
        self.reverse = defaultdict(set)
        self.nodes = set(nodes)
        for a, b in pairs:
            self.nodes.update((a, b))
            self.forward[a].add(b)
            self.reverse[b].add(a)
        if len(self.nodes) > 20000:
            raise ValidationError("Graph exceeds the pilot limit.")

    @classmethod
    def reviewed(cls, version, nodes):
        pairs = version.edges.filter(review="Reviewed", kind="Required").values_list(
            "source_id", "target_id"
        )
        return cls(((a, b) for a, b in pairs if a in nodes and b in nodes), nodes)

    def direct(self, node):
        return sorted(self.reverse.get(node, ()))

    def walk(self, node, backward=False):
        links = self.reverse if backward else self.forward
        previous = {node: None}
        todo = deque([node])
        while todo:
            current = todo.popleft()
            for nxt in sorted(links.get(current, ())):
                if nxt not in previous:
                    previous[nxt] = current
                    todo.append(nxt)
        return previous

    def prerequisites(self, node):
        return list(self.walk(node, True))[1:]

    def dependents(self, node):
        return list(self.walk(node))[1:]

    def path(self, start, end):
        previous = self.walk(start)
        if end not in previous:
            return []
        result = []
        while end is not None:
            result.append(end)
            end = previous[end]
        return result[::-1]

    def subgraph(self, node):
        chosen = set(self.walk(node, True))
        return Graph(((a, b) for b in chosen for a in self.reverse.get(b, ())), chosen)

    def order(self):
        degree = {n: len(self.reverse.get(n, ())) for n in self.nodes}
        roots = [n for n, d in degree.items() if not d]
        heapify(roots)
        output = []
        while roots:
            node = heappop(roots)
            output.append(node)
            for child in self.forward.get(node, ()):
                degree[child] -= 1
                if not degree[child]:
                    heappush(roots, child)
        if len(output) != len(self.nodes):
            raise ValidationError(
                "Required prerequisite cycle. Check "
                + ", ".join(sorted(set(degree) - set(output))[:6])
            )
        return output


def compare(left, right):
    def snapshot(version):
        return {
            n.code: n
            for n in version.nodes.select_related("parent").filter(active=True)
        }

    before, after = snapshot(left), snapshot(right)
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if not a or not b:
            changes = ["Added" if b else "Removed"]
        else:
            changes = [
                label
                for field, label in (
                    ("name", "Renamed"),
                    ("description", "Description"),
                    ("grade", "Class"),
                    ("strand", "Classification"),
                    ("subject", "Subject"),
                    ("kind", "Level"),
                    ("concept_id", "Mapping requires review"),
                )
                if getattr(a, field) != getattr(b, field)
            ]
            if getattr(a.parent, "code", None) != getattr(b.parent, "code", None):
                changes.append("Moved")
        yield key, a, b, ", ".join(changes) or "Unchanged"
