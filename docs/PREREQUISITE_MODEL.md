# Dependency semantics

A → B means A supports B. Required is the only hard edge. Recommended, Related, Cross-subject and Application are contextual. A hard link between two subjects still uses Required. Non-hard cycles are allowed. Incoming and outgoing connections are shown separately. All 14 bundled links are proposals, including 8 Required, 5 Recommended and 1 Cross-subject.

A save takes a transaction and locks the version where supported. SQLite uses the configured IMMEDIATE transaction. Both endpoints need placements. Self edges and duplicate typed edges are forbidden. Kahn sorting checks all non-rejected Required edges including candidates. Import checks the entire proposed set before bulk insert. Use the importer or model save. Raw ORM updates bypass Python graph validation.

`Graph.reviewed(version, tree.concepts)` builds a hard-edge snapshot for visible IDs. Sorted breadth-first search gives direct and transitive prerequisites, dependents, a shortest path and focused ancestor subgraphs. A min-heap makes topological ties deterministic. A visited set prevents repeated exploration. The pilot limits snapshots to 20,000 IDs. Reuse one snapshot per request or batch.

## Investigation

Only Reviewed practice can trigger this rule. Two errors in the latest two independent responses to a target prompt a search of its direct reviewed requirements. Unassessed foundations, repeated independent misses and unresolved practice errors are candidates. A currently actionable item takes precedence, then lower numeric priority, then stable ID. The learner sees the reason, one focused check where available and a reminder to reassess the target. Missing inventory remains explicit. Candidate links alone never trigger a recommendation. No root cause is inferred and no intervention is written by viewing the map. After a check, revisit the original target through its detail page or the existing queue. Automatic diagnostic sequencing is pending.
