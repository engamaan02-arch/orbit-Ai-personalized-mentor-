# Coaching integration contract · 4B

The local coaching engine stores enrollments, scheduled occurrences, student reports and history. No external account access is enabled. See [student workflow](COACHING_ENGINE.md) and [provider boundaries](PROVIDER_ADAPTER_CONTRACT.md).

## Inputs and future extension points

Bind every record to the authenticated owner and an authorized source. Keep a source event ID, revision, last update, provenance and cancellation state. Reject cross-owner IDs. Repeated imports of the same revision should have no effect.

|Input|Use and boundary|
|---|---|
|Class or lecture|Aware start and end, source timezone, recurrence, exceptions, cancellation and optional travel buffer. Convert to local busy intervals, split at midnight, union overlaps and subtract from windows. Reserve calendar time once.|
|Syllabus progression|Course, chapter, lecture and topic IDs, planned and reported coverage dates. Keep proposed mappings separate until reviewed against an active syllabus version and stable concept IDs. Never infer prerequisite credit.|
|Homework and practice|Assignment ID, deadline, estimate, required material, permission status and linked concepts. Match existing requirements before proposing new work. Block unavailable material.|
|Missed lecture|Keep original event, absence status and a single optional catch-up requirement. Recheck relevance, lawful replay availability and capacity. No automatic next-day overload.|
|Reported completion|Record reporter, activity, time and confidence in provenance. Student reports may close a logistics task. They do not verify attention, correctness or retention.|
|Coaching test|Reserve the test slot. Keep external marks, scoring scheme, date and topic breakdown as reported context. Never turn a score into canonical answers or grades.|

## Planning boundary

Use Profile.minutes, PlanningPreferences, dated DailyAvailability and the existing planner contract. Establish whether imported availability already excludes class time to prevent double subtraction. Respect zero days, commitments, protected work, study caps and existing assessments. Surface conflicts and shortfalls before acceptance. A changed class, assignment or mapping should invalidate affected previews. Re-evaluate remaining work with the planner and preserve completed activity, historical versions and open attempts.

Only the existing eligible independent assessment, grading and mastery services can establish academic evidence. A reported lecture, video, attendance or coaching result may motivate investigation. Require fresh eligible questions for verification, including the configured delay for retention. Keep Demo and Reviewed separate.

## Missing dependencies

The local adapter accepts fixed dates, weekly expansion, edits, cancellations and explicit progress. study.coaching_plan.project augments the existing candidate list with flexible assignments and returns fixed spans and suggestions. reserve merges spans. Enrollment and occurrence revisions participate in the planner digest. No import activates a replacement plan. Changes require student preview and acceptance.

Future provider identity, authenticated permission feeds, recurrence exceptions beyond manual edits, verified attendance, score import, alias reconciliation and revocation are unresolved. Do not infer platform access or external verification.
