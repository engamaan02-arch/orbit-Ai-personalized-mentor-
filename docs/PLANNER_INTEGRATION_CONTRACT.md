# Phase 4A input contract · 3D.1

This describes local Python reads. No planner, external service or new route is activated. Bind every read to the authenticated owner. Select a validated workspace on the server. Use one aware UTC instant for mastery and queue reads, and the configured local date for daily availability. Preserve unknowns and never pool Demo, Reviewed and Independent.

|Input|Existing source|Interpretation|
|---|---|---|
|Available minutes|DailyAvailability for user and local date, else Profile.minutes|Zero is an explicit override. Today reserves 20% then subtracts estimated use, floored at zero. See study.views.home.|
|Student context|study.diagnostics.preparation(user)|Goals, exam year, preferences, weaknesses and recent mock totals are private self-reports. No mastery credit.|
|Concept profile|study.mastery.states(user, mode, at=instant, code=optional_code)|Dictionary by stable concept ID. Read mapped, syllabus, state, sufficient, independent, correct, families, supporting IDs, policy and reasons. No independent evidence means unknown performance.|
|Diagnostic signals|study.diagnostic_report.diagnostic_state(user, mode)|Open sessions give stage and budget only. Closed profile.findings contains state, positive and negative IDs and reasons. Distinguish suspected and confirmed difficulty, uncertainty and contradiction. Handle absent profile or empty findings.|
|Retention|study.revision.plan(user, mode, at=instant) then states[code]|last_success, last_failure, last_correction, last_retest, last_delayed, passed, failed, reviews, retained, interval in days, aware due or null, ready and whole days overdue. Age is not observed failure.|
|Revision choices|Same plan result|actionable, upcoming and blocked contain task dictionaries. due, reopened and gaps list IDs. Due includes blocked work. Only actionable can start. active identifies an unfinished check.|
|Correction|study.engine.queue(user, mode) and plan task.issue_id|Use exact issue identity and task.required. Keep distinct causes separate. A concept has one ranked suggestion but may have several notebook issues. Preserve retest confirmation.|
|Prerequisites|study.diagnostics.scope and study.graph.Graph.reviewed(version, nodes).direct(code)|Limit nodes to reviewed published placements. Use only reviewed Required links. Check study.knowledge.investigate for a possible direct gap. No transferred credit or inferred cause.|
|Inventory and duration|Task available, resource, question_id, required, seconds, estimated_seconds, blocks|Seconds cover the candidate question. Missing duration is unknown. A resource flag indicates a link. Check permissions before delivery. Preserve all blocks including active slot, reserved diagnostic, missing mapping, content and sign-off.|
|Deadline|study.mastery.policy().horizon and rules.exam_window|Optional configured timestamp, never an inferred official date.|
|Priority|Task priority, level, reason_codes, priority_notes, explanation and action|Current codes are due, overdue, conflict, failure, pending, corrective, foundation and exam. See REVISION_PRIORITY_MODEL.md for weights and tie breaks.|

Use the states already returned by plan for a full queue. Do not serialize ORM objects, raw question records, answers or private preparation text. Respect diagnostic result locks. Recheck the live task at POST /revise/<code>/ with item and CSRF, plus completed=yes for retests. Refresh on 409. Recommendations do not reserve inventory. Use the current policy version and syllabus ID when comparing snapshots.

## Remaining dependencies

Daily capacity currently lives in a view. There is no shared calendar, reliable resource completion or duration feed, official exam horizon, calibrated workload estimate or multi-day constraint model. Diagnostic and ordinary queue reads use live time and inventory. The optional instant does not reconstruct historical approvals. Legacy issue dates can differ from the concept schedule. No approved P0 inventory or reviewed graph exists locally. Future engineering may use isolated fixtures with explicit direction.
