# Phase 3D learning profile

Open /learning/ from Today on schema 0009. Local personal acceptance passed in 3D.1. Use the isolated preview for demonstrations. Switch workspace on Today. /learning/ohm/ shows one concept, the current evidence behind it and historical decisions. /map/ uses the selected published map. With no map, Demo still works. Unknown objectives have no percentage or score. A count is coverage only.

## Python interface

Use an authenticated owner and a server-selected workspace. Import states from study.mastery and plan from study.revision. These return Python dictionaries with aware datetimes. They do not call external services.

```python
profile = states(user, "Demo", at=when)
one = states(user, "Demo", code="ohm", at=when)["ohm"]
queue = plan(user, "Demo", at=when)
for task in queue["actionable"]:
    print(task["code"], task["action"], task["estimated_seconds"])
```

- states returns a dictionary by stable concept ID. Each row carries state, sufficient, independent, correct, families, evidence_units, skills, difficulties, events, supporting, reasons, corrective, conflict and reopened. Supporting lists up to twelve recent independent IDs. Events provide the complete eligible sequence. See [evidence policy](MASTERY_EVIDENCE_POLICY.md).
- last_success, last_failure, last_activity, last_correction, last_retest, last_delayed, passed, failed, interval, due, overdue, ready, retained and reviews describe [retention](RETENTION_ENGINE.md). Empty times are null.
- plan adds states, actionable, upcoming, blocked, active attempt ID, policy and ID lists for due, reopened and gaps. Each task includes required purpose, issue_id, question_id, available, resource presence, blocks, priority, level, reason_codes, explanation, action and seconds. It contains no answer keys. See [priority](REVISION_PRIORITY_MODEL.md).
- at controls evidence cutoff and urgency. It does not reconstruct old rights, inventory or grades. Use replay on eligible events sorted internally by UTC submission instant and attempt ID with the original policy and clock for deterministic calculation. Policy and grade history explain changes. Never pass the internal include_open flag to a student request.
- Profile detail and grading scope replay to one concept. Full lists and map summaries use batched reads. The latest published year and creation time select the profile syllabus. A specific map can have different historical coverage. Rebuild by reading again. There is no cache to invalidate or worker to start.

Each submission and controlled correction records a LearningEvent inside its transaction. Events preserve prior and resulting summaries, policy, reasons, supporting IDs and timestamp. Data from before 0009 can be replayed but has no fabricated historical transitions. Time, permissions and policy changes are derived on read and do not generate background writes. Old history remains labelled separately. Correction and invalidation preserve diagnostic snapshots. Current reviewed reports exclude withdrawn support and warn when the exclusion set differs.

No academic sign-off, validated mastery predictor, planner or runtime AI is included.
