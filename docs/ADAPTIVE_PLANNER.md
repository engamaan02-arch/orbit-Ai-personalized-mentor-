# Orbit adaptive planner · Phase 4A

The planner creates a daily schedule and a provisional seven-day view from the student's current evidence, eligible inventory and local availability. Engineering acceptance used synthetic fixtures. Phase 4A.1 verified personal SQLite on 0010. Use isolated fixtures for synthetic exercises. The real academic pilot remains blocked.

## Student workflow

1. Sign in and select a workspace. Set daily free minutes on /settings/. In /planner/settings/ enter an optional exam or syllabus target date, weekend minutes, preferred subjects, rest days, session length, breaks, windows and existing commitments. No official date is supplied.
2. Use local ranges such as `Mon,Wed 08:00-10:30` or `* 16:00-19:00`, one per line. Split overnight windows at midnight. A dated change on /planner/ overrides even a rest day. Enter zero for a day off or blank to remove the exception.
3. Preview the schedule. Inspect today's changes, capacity, breaks, overdue checks, required study, missing inventory, timing and later days. Accept to save a new version. The dashboard links to the latest accepted version. Quick practice remains independently available.
4. Protect an important task or defer it for today, then preview again. Start an eligible task in its window. Complete or stop an opened study activity. Minutes are self-reported. Questions use the existing shuffled quiz, save, resume, submission and grading flow. A scheduled Diagnostic is a single fresh check. The full adaptive program is available from /diagnostics/.
5. Review the change notice and preview again after submitting, changing availability or missing work. Historical links show the original schedule and activity for that version alongside current outcomes. The latest 30 versions appear in the list.

## Interpretation

- Demo uses unverified questions. Reviewed requires existing academic sign-off, approved and permitted questions and published reviewed placements. Independent holdouts stay outside ordinary planning. An open assessment slot applies across workspaces.
- The engine proposes one current assessment requirement per concept, plus applicable study and optional guided work. Chapter and mixed tags describe one question. There is no full mock or chapter paper generator.
- A learning resource is a link on a reviewed placement. A notebook correction can use the student's own eligible mistake. Opening a page, logging study and completing assisted work confer no independent credit.
- Known workload includes unblocked estimates. Coverage counts concepts with direct independent evidence over the concept set returned by revision. Unknown performance remains unknown. Missing content, later mistakes and hypothetical new reviews cannot be priced reliably. Dates and shortfalls describe current estimates only. No calibrated score, guaranteed syllabus completion or educational benefit is claimed.

See [algorithm](PLANNING_ALGORITHM.md), [priority](PLANNING_PRIORITY_POLICY.md), [replanning](REPLANNING_AND_BACKLOG.md), [service contract](PLANNER_INTEGRATION_CONTRACT.md) and [synthetic acceptance](TESTING.md).
