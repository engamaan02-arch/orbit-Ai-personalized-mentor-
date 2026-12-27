# Request flow
Django login middleware protects study routes. Templates post CSRF-protected forms to study/views.py. A one-item attempt doubles as the response. quiz.js serializes saves. Server revisions reject stale writes. SQLite IMMEDIATE transactions serialize starts and grading. Repeat submits return the stored result.

study/engine.py derives concept status and recommendations from submitted attempts. Choose due checks, confident errors, other correction work then unseen concepts within remaining capacity. Manual Practice is student-controlled. No worker or API dependency. Add persisted jobs when background work arrives.

The queue batches demo history, root issues, unused question families and concepts. One concept can have several independently actionable rows. The server resolves the posted concept, issue and item against the signed-in learner's current eligible rows inside a transaction. A delivered attempt binds the issue, family and display order. The browser only posts displayed positions. Grading uses canonical identity and updates the bound issue alone. An uncertain untargeted answer can request the second diagnostic. Optional guided work leaves independent deadlines and counts untouched.

A failed save keeps the draft in memory and blocks submission. Lost acknowledgements are handled conservatively. Retrying a committed revision returns a conflict. The comparison link opens the server version separately without replacing local choices.

## Phase 3A services
study/validation.py holds deterministic structural rules. study/imports.py performs bounded parsing, duplicate screening and atomic ingestion. study/content.py owns staff decisions and inventory eligibility. study/regrade.py performs signed-preview-compatible impact calculation and transactional regrading. study/bank_views.py extends Django Admin. The existing engine and views continue to schedule and grade attempts. See CONTENT_ENGINE.md for the end-to-end flow.

## Phase 3B

The Django monolith adds a versioned adjacency list. study/syllabus.py validates bounded files and bulk writes one draft in level order. study/graph.py traverses snapshots and compares versions. study/knowledge.py combines concept placements with the existing queue and inventory. study/map_views.py serves the student tree and staff inventory. No background worker or external inference is required. See [service contracts](KNOWLEDGE_GRAPH.md).

## Phase 3C

[Diagnostics](DIAGNOSTIC_ENGINE.md) is a state machine inside the existing Django app. The policy module validates staff settings. The diagnostics service snapshots scope and configuration, calls bank eligibility, reads reviewed graph edges and records a deterministic selection. Diagnostic views own program transitions. The quiz view owns canonical response saves and grading. DiagnosticItem only links that attempt to a stage and stores its selection, active clock and original outcome. No second grade ledger exists.

The report module separates recomputed observations from the immutable close-time snapshot. The map reads the current overlay alongside ordinary evidence. The correction transaction marks historical reports stale. Read interfaces are private Python functions intended for future internal consumers. No external inference service or background worker is needed.

## Phase 3D

[Learning profile](MASTERY_ENGINE.md) uses study/mastery.py for eligible replay and study/revision.py for task ranking. The existing quiz, content gates, issue targeting and regrade transaction remain authoritative. Study views own authentication context and delivery. The map reuses the same replay function. Grading and regrading append a compact event within the existing atomic write. Profile and map reads do not write state. No external provider or worker is required.

## Phase 4A · Adaptive study planning

The [local planner](ADAPTIVE_PLANNER.md) consumes the [integration contract](PLANNER_INTEGRATION_CONTRACT.md). study/planning_rules.py validates calendar and policy inputs. study/planner.py composes the existing revision result, closed findings, content selection and reviewed graph, then schedules without writes. study/planner_views.py handles owner-scoped previews, signed acceptance, activity and launch via the existing quiz service. Templates present the decisions. The dashboard links to the active plan. No background tasks, external providers or planner-created mastery events are involved.

Policy and availability changes, missed work, regrading and new evidence are handled by explicit preview and acceptance. Existing schedules stay available for comparison. Live launches recheck eligibility. The deterministic service remains authoritative for future coaching or mentor clients.

## Phase 4B · local coaching

study.coaching_views binds Django sessions to enrollment scope. study.coaching validates local input, confirms schedule changes and records report and mapping revisions atomically. study.coaching_plan projects occurrences onto study.planner, using its existing ranking, calendar, workload limits, locks and activity lifecycle. Student reports never call the grader. Independent verification reuses the existing quiz, revision and mastery services. See [contract](COACHING_INTEGRATION_CONTRACT.md) and [future mentor boundary](AI_INTEGRATION_CONTRACT.md).

## Phase 4C · single database selection

[Explicit settings](POSTGRESQL_SETUP.md) keep the original SQLite default and select one PostgreSQL target per process. The optional Psycopg wheel is confined to PostgreSQL environments. Django login, database sessions, permission checks and Python grading continue to apply on both engines. No second auth system or browser database client.

SQLite keeps IMMEDIATE writes. PostgreSQL uses ordinary READ COMMITTED transactions. Within atomic writes, study.locking.lock_student locks the existing user before checking active slots, diagnostic transitions, quiz writes, plan acceptance, task actions, course registration, import and progress. This protects first writes where a child row might not exist. Regrade serializes by question, then locks attempts and related issues in primary-key order before rechecking the preview. Constraints, signatures and revision checks remain in place. These locks cover specific paths. They do not establish global serializability across background imports, staff actions or every profile edit.

## Phase 4C.1 · development access

config.supabase_settings is an explicit development entry point. It loads one protected role profile, applies the standard Django settings and removes the temporary environment values. Connection checks enforce verified PostgreSQL transport, database and role identity, trusted search path and privilege separation. The migration graph and all grading services remain shared with SQLite. [Hosted security](DATABASE_SECURITY.md) and [recovery limits](CLOUD_DATABASE_MIGRATION_PLAN.md) describe the tested scope.

## Phase 5A

[Offline source lab](AI_ARCHITECTURE.md) adds an opt-in Django app with staff document services, owner-scoped reads, budget controls and validated extractive responses. Existing learning services retain all decision authority. No external inference, new backend or browser database client.
