# Phase 5E.2 controlled import acceptance plan

No persistent import authorized under Phase 5E.1. Eligible review pack contains 2,725 generated Guided candidates with 63 intact original families; 7,275 quarantined. Additional 56 original lesson and Guided MCQ drafts are a separate source/versioned pack. All are pending independent academic review. 115 source family diversity remains the complete archive denominator.

A separately authorized acceptance should:

1. Independently review mapping candidates and scientific content, keep questionable IDs quarantined, preserve external IDs, source attribution and archived review decisions. Verify rights for privately provided original material before defining the unverified local source. Do not activate publishing privileges.
2. Freeze approved-for-staging pack checksum, canonical mapping version and explicit family/type/Guided-only policy. Check archive hash and all candidate batches. Rehearse with the actual current schema and backup. The existing test-only 10K guard must remain disabled for ordinary persistent operations until a separate reviewed upgrade path is authorized.
3. Stop relevant local writers and make a timestamped SQLite API backup, integrity and foreign key checks, restore into a new disposable copy and compare historical row fingerprints. Never flush or reset. Only authorize a pending-only import after that copy succeeds. Supabase transfer requires separate explicit authorization.
4. Rehearse bounded batch import with existing importer, reject code/fingerprint collisions, preserve batch digests and review provenance, repeat idempotently. Do not modify or remove 56 legacy stubs; they are excluded from publication and substantive coverage.
5. Independently review source permission, official/provisional syllabus placements, learning documents and questions. Reissue old incomplete pending snapshots with canonical `--prepare-review` after prerequisites are genuinely met. It creates pending document revisions, never approves them.
6. Only index currently eligible reviewed material with the new alias2 embedding identity. Preserve old vectors and audit history; no remote embedding requests. Test student workspace isolation and active assessment protection.
7. Update progress and acceptance evidence, and obtain separate Phase 5F direction. No student-facing academic activation while approvals, verified content and source rights remain absent.

The private reports and test-only runner are staged under .audit/phase5e1. Do not export private personal data or answer keys publicly. No historical questions or NCERT content have been acquired.
