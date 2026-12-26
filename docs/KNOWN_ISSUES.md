# Local demo limits
- The pilot is on 0005_content. Older databases need a backup and restore rehearsal before upgrade. The previous server logged a Review error. The route returned HTTP 200 on an isolated copy after upgrade. The original cause was not established.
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
