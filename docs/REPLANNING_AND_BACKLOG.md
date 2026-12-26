# Plan changes and backlog

## Lifecycle

- POST /planner/preview/ creates a temporary draft with a signed token bound to owner, workspace, instant, reason and snapshot digest. Accepting within 15 minutes on the same local day rebuilds the inputs for that instant and compares the digest. The previous accepted version becomes historical. Replaying the accepted token against the latest version returns that version. Invalid, changed or stale requests return 409.
- Accepted daily records are append-only through the service. The highest generation is active for its day. Later roadmap dates are forecasts. They never activate themselves. An active plan may have partially or fully completed work, derived from its tasks. Keeping the existing plan discards a draft.
- A planned key may be protected, deferred for the day, opened for study or linked to an assessment. Study can be completed with reported minutes or stopped for today. An assessment stays in progress until it is submitted, skipped or invalidated through the assessment service. An interruption keeps the resume link. The task does not create another grade, mistake or revision record.
- Action history records the originating plan, command, instant, status, lock, reported time and attempt reference. The immutable schedule stays separate from live outcomes. Locks prefer feasible work without overriding dependencies, time limits or eligibility.

## Changes

The planner flags changes using owner-scoped activity and availability, current policies, inventory, source and graph information. A change notice may be conservative. A new preview reads current eligible mastery and findings, so regrading, revocation, new evidence and reopened issues can remove or replace suggestions without changing earlier snapshots. Opening a saved plan does not generate a replacement.

POST /planner/{id}/action/ rechecks the owner, workspace, current generation and work timestamp with event count. Launch also rechecks current eligibility, policy, supporting evidence, study dependencies, slot, due time and estimated capacity. The existing quiz rechecks admissibility. Atomic writes use SQLite IMMEDIATE transactions. Database uniqueness constrains generations, work keys, exposure and active attempts. Concurrent stale tabs receive a conflict or resume the same in-progress question.

The latest daily generation from each recent day supplies a set of missed keys. Only still-relevant live candidates receive a single carry bonus. Today's explicit deferrals can be placed on later days. Completed and in-progress assessments remain linked. An open study activity stays accessible from recent activity even if its time window closes. A missed day produces no negative evidence or additional hours. If capacity is insufficient, remaining work is listed with reasons. After a time or inventory change, review the preview and accept a new version.

## Phase 4A.1 acceptance guards

If the first planned task's local start minute has passed, refresh the preview. Identical scheduling inputs and output reuse the current version, ignoring changes only to the comparison and base-version fields. Protected work displaced from today has an explicit warning. It may move later or remain blocked. Self-reported completion records an activity only.
