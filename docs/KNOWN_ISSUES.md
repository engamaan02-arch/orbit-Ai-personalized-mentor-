# Local demo limits
- The Phase 3A.1 pilot used 0005_content. Older databases need a backup and restore rehearsal before upgrade. The previous server logged a Review error. The route returned HTTP 200 on an isolated copy after upgrade. The original cause was not established.
- Local HTTP and debug settings trigger five deployment warnings. Before hosting, configure HTTPS redirection (W008), secure session and CSRF cookies (W012, W016), disable debug (W018) and enable HSTS (W004) after verifying HTTPS. Use a production server and follow DEPLOYMENT.md.
- Legacy snapshots retain previously recorded links and statuses, including any historical inconsistencies. Missing or overwritten links cannot be reconstructed. Legacy unfinished attempts have no inferred target. Review uncertain history manually.
- A wrong corrective answer initially stays linked to its target. Use Edit cause & note to identify a different cause or explicitly separate a miss. Confirm the cause before taking the next check. Later edits do not rewrite earlier outcomes.
- Only 24 unverified English seed questions ship with the app. A fresh-family shortage can prevent further independent testing. Guided practice is optional and excluded from independent evidence. The interface is English. Imported language labels do not translate any material. The planner estimates capacity and still lacks calendar integration.
- Unsaved edits exist only in the open tab. Browsers may suppress close warnings, especially on phones. A dismissed or closed tab can lose unsaved work. Retry a failed request. For conflicts compare the saved tab, then continue there. No automatic merging.
- Tested in headless Chrome with two viewport sizes. No physical device or cross-browser acceptance testing. SQLite files, backups and exports contain private data. Keep them local.
- Official rules, broad academic validation, full exam delivery, runtime AI and production hosting remain separate work.

## Phase 3A limits
- Single-answer four-option checks only. Mock and simulation are inventory purposes. Independent mode explicitly consumes single reserved items. No complete timed mock generation or official scoring.
- Review decisions are human attestations. Source flags never establish rights on their own. No reviewed syllabus, NCERT text, authorized PYQs or reviewed diagrams are included. Local static diagrams are public to anyone with server access. Keep private assets out of this directory.
- Duplicate heuristics flag numerical variants and normalize case. They may conflate different case-sensitive notation or miss paraphrases and translations. Inspect before reusing or approving families.
- Bounded all-or-nothing imports, successful batch history and downloadable preview reports. Administrative export includes private answer keys. No file-based update of delivered versions.
- Regrading is synchronous. Finish open attempts before applying a correction. Pre-audit missing history cannot be reconstructed. Benchmarks exclude concurrent writers, physical phones and production database latency.

## Phase 3B limits

- Phase 3B code needs 0006_knowledge_graph. Personal SQLite has been upgraded to 0006. No syllabus was imported, so the personal map shows its empty state. For older files follow [the controlled upgrade procedure](DEPLOYMENT.md).
- Unit IDs and reference pages were reconciled for 2026 only. Detailed subtopics, teaching groupings and edge rationale still need human audit. Class 11/12 tags are internal. No qualified 2027 source or reviewed academic inventory was available.
- Profiles inspect the full visible tree and learner history once per request. The unit list is paginated. Very large single units and deep histories need further measurement. Comparisons rely on placement codes. Ambiguous mappings require human resolution and a new version. No retroactive concept remapping or automatic multi-step investigation.
- The map exposes reviewed links where supplied. No learning resources are bundled. Activity covers submitted checks only. The pilot does not assign strong mastery from sparse evidence.

## Phase 3C limits

- Phase 3C.1 upgraded personal SQLite through 0008_paused_attempt. Use an isolated preview or follow [the authorization and rehearsal procedure](DEPLOYMENT.md). The personal map remains empty.
- The default policy disables Reviewed diagnostics. The preview has six Demo diagnostic questions, two per objective. Investigation can exhaust one objective before confirmation. The remaining demo questions have separate learning and retention purposes. Nine proposed AI items are drafts only.
- The role order and one-hop bound are fixed. Counts, time, weights and evidence thresholds are configurable. Active clocks are soft admission limits. Up to 30 seconds count after last contact. Long network gaps can undercount. Visible idle tabs can keep sending heartbeats. Only persisted answer changes are measurable. Previously delivered families stay exposed even after cancellation.
- Pause permits study, map access and practice outside sampled concepts. Finish practice before resuming. Diagnostic feedback and export remain locked until closure. The latest non-cancelled sample is an overlay. Cumulative concept evidence remains in the usual profile. Sparse evidence, contradictory outcomes and missing inventory cannot support an exam prediction.
- Repeated skill errors can prompt hypotheses. Content labels, prerequisite relevance and evidence thresholds need specialist validation. No real student acceptance, calibrated ability model, physical device test, concurrent production load test or external AI evaluation has been performed.

## Phase 3D limits

- Personal SQLite reached 0009 in Phase 3D.1. Older installations require controlled upgrade. Follow [the controlled procedure](DEPLOYMENT.md). The learning preview uses isolated Demo data only.
- Evidence units, recency, thresholds and priority are configurable heuristics without educational calibration. A recorded correction is self-confirmation. Offline feedback, resource completion and actual attention are unobserved. No full chapter, mixed or mock runner is supplied. Context tags support individual questions.
- Current replay uses current eligibility and policy. Historical snapshots remain separate. Pre-0009 attempts lack recorded transitions. Date-only issue reminders and frozen diagnostic dates may differ from the latest concept schedule. A queue item represents one target per concept. Other issues retain separate notebook history.
- Full reads scale with eligible history and the graph. The blocked section paginates display. Very long histories, large correction batches, simultaneous writers, real devices and longitudinal retention remain untested. Academic use remains blocked.

## Phase 4A · 27 December 2026

- Personal SQLite reached 0010 in Phase 4A.1. No active personal staff account can add planning policies. Admin acceptance used isolated permissions. The built-in policy works without a staff account.
- The local greedy schedule is provisional. Work can remain deferred despite aggregate spare minutes because of fragmentation, commitments, prerequisite gates, exhausted category caps or inventory. Timing uses local minute slots. Only the diagnostic subsystem provides bounded observed active seconds. Reported study and question estimates are approximate. Workspace budgets are separate and do not measure total cross-workspace effort.
- GET checks availability and evidence signals. Updates require preview and acceptance. Time passing alone can change feasibility, and starts recheck it. Change notices can include unrelated inventory edits. A stale launch can require a fresh preview. Protecting a requirement gives preference without reserving a fixed clock time.
- One assessment requirement per concept, one guided opportunity per issue and provisional forecasts through seven days. Forecast capacity is bounded to 366 days. No full paper generation, resource telemetry, external synchronization or AI integration. Browser sizes were simulated in desktop Chrome. High-contention writers, long-term usage and physical devices remain untested.
- Academic pilot remains blocked. Zero approved questions and reviewed links locally. Review and rights for 33 P0 families and three learning resources, reviewed placements and prerequisites, specialist sign-off and syllabus verification are outstanding.

## Phase 4B

- Personal 0011 passed controlled acceptance. No authorized personal coaching mapping reviewer or approved inventory currently exists. Staff tests used fixtures. Exact shared activity metadata can still merge distinct occurrences or miss near duplicates.
- Manual entry and JSON only. External attendance, elapsed attention, score provenance, rights and semantic topic matching cannot be verified automatically. Whole nonnegative score schemes only. No external APIs or provider authentication.
- Recurrence uses fixed seven-day offsets. Changes to individual occurrences require manual edits. Course dates are import bounds. Flexible duplicate matching uses exact metadata, so near matches need student review. Large histories and simultaneous writers have no stress-test guarantee.
- Preview is required after progress changes. Very short slots can defer chunks. Fixed classes may themselves conflict with rest, breaks or one another. Estimated workload and priority have no educational calibration.
- Academic acceptance remains blocked. Existing five local deployment warnings remain. Mobile testing used a Chrome viewport only.

## Phase 4C · remaining limits

- The simultaneous-start IntegrityError reproduced on PostgreSQL is fixed in the exercised path. Two independent connections and one local collation do not establish production concurrency, Unicode equivalence or sustained load behavior. Recheck competing staff edits, assessment starts during revocation, pooled state and timeouts on the intended platform.
- The extracted local PostgreSQL package has no pg_dump or pg_restore. Logical synthetic parity passed. Physical disaster recovery and a PostgreSQL archive restore remain separate acceptance work. No personal cutover loader exists.
- Phase 4C.1 resolved the initial hosted connection and permission checks. PostgreSQL 17.12 lab lacked vector. The managed catalog lists it without installation.
- Academic gates stay closed. The last accepted inventory had zero approved questions, reviewed learning links, reviewed syllabus placements and dependencies. Synthetic approvals only exist during tests. The provisional syllabus, specialist review, permissions and pilot content requirements are unchanged.

## Phase 4C.1 remaining limitations

A verified Ireland session still measured 193 ms median SQL round trips and 7.79 s for the 28-query synthetic planner. Use a closer application host and measure service round trips before wider use. The Data API setting is owner-confirmed. The private schema and object denials were verified independently. No per-student RLS policy, horizontal scaling, failure under load or production hosting was tested. Logical application recovery excludes secrets, roles, grants, sessions and storage. Native pg_dump and pg_restore utilities were unavailable locally. Deployment warnings W004, W008, W012, W016 and W018 are unchanged on local settings. Academic acceptance remains blocked.
