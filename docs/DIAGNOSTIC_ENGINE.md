# Diagnostic workflow · Phase 3C

Orbit can run a three-stage sample over multiple sittings. There is no calendar lock. A diagnostic uses the same attempt, family exposure, grading, correction and review queue as practice. Ordinary single-question checks are still available.

## Try the workflow

1. Use a **disposable database at study.0008_paused_attempt**. See [upgrade precautions](DEPLOYMENT.md) before touching existing records. The personal file reached 0008 on 27 December.
2. Sign in. Complete the name, language and time fields under `/settings/`. Optionally add exam year, target, previous scores, experience, strengths, subject confidence, chapters, coaching, resources and priorities. Record a completed mock under `/mock/`. Neither source creates an assessment.
3. Open `/diagnostics/`. Choose Demo for unverified examples. Reviewed requires separate sign-off. Each limit is a per-stage cap. Leave both blank for policy defaults. If another quiz is open, resume it first.
4. Use `/quiz/<attempt>/` to answer, choose confidence, skip, explicitly say you do not know, or save and pause. Changes save against an attempt revision. Refresh restores order, answer and confidence. Wait for save acknowledgement. A stale tab must reload.
5. Continue after each submission. Stage changes happen when the server selects the next item. A pause stops active question time. Time between items is free. After the last contact, up to 30 seconds can still count. Finish early for a partial report, or cancel to stop and retain submitted work. Either discards the open response, marks it invalid and preserves exposure.
6. `/diagnostics/<session>/` resumes an open item or shows stage controls. After closing, this address shows the report, evidence drill-downs and available corrective work. Add `?snapshot=1` to view the original summary. Each result link opens the current grade and audit history. Switch back to the corresponding workspace on Today to access live actions. Check `/review/`, `/practice/` and `/map/`. A published map is optional for Demo.

One active diagnostic is allowed per user. Running sessions redirect study pages. Pause preserves the attempt and releases its slot. Practice excludes concepts sampled in the open session. Finish any ordinary check before resuming. Session results and export wait for closure. This prevents early solution review. Submitted responses are graded inside the existing transaction. A duplicate submission cannot grade twice. The session revision separately guards progress controls. A new session never clears history. Workspace exposure checks remain global so changing mode cannot recycle a seen family.

## Staff

- `/admin/study/diagnosticpolicy/` shows the active rule version and reviewed family counts to staff with policy, question and syllabus node view permissions. Counts precede learner exposure, time and similarity checks. Also inspect `/admin/study/question/coverage/`.
- Add a uniquely named policy using the JSON defaults, retaining the three fixed stage roles. The newest row governs new sessions. A policy is append-only. Disable Reviewed mode with a new policy to suspend delivery. Never enable it to bypass [pilot requirements](DIAGNOSTIC_CONTENT_REQUIREMENTS.md).
- `/admin/study/diagnosticsession/` exposes configuration, timestamps, stopping reasons and the original snapshot. `/admin/study/diagnosticitem/` contains the selection and submission logs. Grant view permissions only to authorized reviewers. Staff controls are separate from the student interface.

## Python read interfaces

Pass the authenticated owner. These functions are internal and make no network calls.

|Call|Result|
|---|---|
|`study.diagnostics.preparation(user)`|Optional personal context and three most recent self-reported mocks. Treat as private.|
|`study.diagnostics.readiness()`|Active settings, published syllabus and inventory by subject before learner exclusions.|
|`study.diagnostic_report.diagnostic_state(user, workspace)`|Active stage and remaining budgets, or last state, stop log, session findings and live corrective queue including issue IDs, guided availability and due dates.|
|`study.diagnostic_report.report(session)`|Findings, response IDs, recency, coverage, unassessed IDs, gaps and probes recomputed against effective grades. Use only for an authorized closed session.|
|`study.diagnostic_report.current(user, workspace, version=None)`|Latest non-cancelled diagnostic in scope. Suppresses observations superseded by later independent responses. Session counts and gaps still refer to the sampled session. Use the graph profile for cumulative evidence.|

The current map joins this diagnostic overlay to [existing profiles](KNOWLEDGE_GRAPH.md). The overlay can be empty after a new session with no stock. The map still shows cumulative assessments. No AI provider, ability model or timetable is involved.

See [selection](DIAGNOSTIC_ALGORITHM.md), [evidence](DIAGNOSTIC_EVIDENCE_POLICY.md) and [test results](TESTING.md).
