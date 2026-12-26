# Phase 3B · Knowledge Map

Open `/map/` from Today, Practice, Review or Progress. Select an available version and filter by subject, exact class tag, branch, evidence or text. Expand a unit and chapter, then follow a concept. Detail URLs use `/map/<version>/<stable-concept>/`. Only Provisional and Official versions are student-visible. Candidate objectives are labeled. Rejected and inactive branches are hidden.

[Sources](SYLLABUS_SOURCES.md) · [Import and admin](SYLLABUS_IMPORT_GUIDE.md) · [Dependency rules](PREREQUISITE_MODEL.md)

## Python interfaces

```python
from study.graph import Graph, compare
from study.knowledge import Tree, profiles, context, summary

tree = Tree(version)
data = profiles(tree, user, "Reviewed")
report = summary(tree, data)
focus = context(tree, data, concept_code, "Reviewed")
graph = Graph.reviewed(version, tree.concepts)
ordered = graph.subgraph(concept_code).order()
changes = list(compare(version, next_version))
```

Pass the authenticated owner and authorized workspace. Reuse the same version and mode for all calls. Tree supports ancestors, descendants and coverage over selected node lists. Profiles return counts, current issue IDs and statuses, recent results, due dates, independent family counts, optional guided accuracy, retest status and eligible queue item IDs. Summary lists unknown concepts, weakness candidates, due checks and supply gaps. Context returns source and permitted resource links, local relationships and an investigation. For independent supply use `study.content.inventory("Reviewed", user, purposes=["Diagnostic", "Practice", "Sectional"])`. Recheck eligibility through the existing POST start route. Keep keys, personal records and reserved item content out of external prompts.

## Meaning of coverage

- Source coverage counts cited units against a declared source total. Review counts are separate. A citation is a locator. Topic coverage counts internal groups with a visible objective.
- The denominator is the distinct concept IDs in the filtered slice. Repeated placements count once per slice. An objective can appear in more than one slice. Do not sum overlapping slices.
- Inventory counts concepts with at least one currently eligible fresh family. Reviewed supply and selected workspace supply are distinct. A fresh family may belong to a later stage.
- Assessment counts concepts with independent evidence. Activity counts concepts with valid submitted checks, including guided work. No lecture or time estimate creates evidence.
- Accuracy divides correct independent answers by independent responses. Unknown concepts stay unassessed. Delayed evidence requires an independent retention response. No readiness score or mastery probability is computed.
- The existing distinct-v1 queue supplies observed practice states. Sparse evidence is labeled. No new threshold assigns Likely strong. Open issues and reopened weaknesses are shown separately from evidence quantity.

The question's stored syllabus, primary ID and delivered version remain historical facts. Explicit reuse projects the same stable concept history into another version of the tree. Secondary and prerequisite labels add context only. Mapping changes use new question versions for future delivery. There is no automatic transfer of earlier grades to another concept. The existing audited regrading service remains specific to answer corrections and invalidation.
