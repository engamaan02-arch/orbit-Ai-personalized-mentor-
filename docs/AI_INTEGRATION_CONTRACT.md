# Future mentor read contract

No runtime AI, retrieval or external transfer is implemented. The following are internal Python sources, not a public API. Authenticate the owner and select an allowed workspace on the server before every read.

|Need|Source and trust|
|---|---|
|Schedule and progression|study.coaching.records(user, mode) for active courses. Read external ID, origin, times, kind, state, revision and self-reported covered minutes|
|Backlog, homework and capacity|study.planner.build(user, mode, at=instant) on explicit preview. days contain classes, fixed, total, flexible, independent_capacity, rows and conflicts. Read deadlines, deferred work and blocks separately|
|Test context|Activity.result carries student source and verified false. Never interpret aggregate marks as skill evidence|
|Mapping|Activity.mapping, syllabus, reviewed and current catalog eligibility. Unreviewed proposals are contextual only|
|Evidence|study.revision.plan(user, mode, at=instant) supplies eligible concept states, sufficiency, retention and supporting IDs. Preserve unassessed states|
|Decisions|Owner and workspace scoped StudyPlan snapshots and PlannedWork outcomes. Compare the input digest and flag stale schedules. coaching is keyed by activity ID|
|Provenance|CoachingLog by owner and enrollment, source, actor and revision. Historical events describe changes, not academic proof|

A future integration needs consent, minimization, redaction, retention controls, authenticated provider verification and a separate safe response schema. Do not send raw logs, free text, links, identity, credentials, quiz content or answer keys. Explanations may reference reported effort, observed independent evidence and estimated time separately. Proposed schedule changes must go through student preview. No mentor may directly alter approvals, grades, plans or evidence.
