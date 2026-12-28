# Orbit 10K import rehearsal · Phase 5E.1

Source pack `.audit/content-staging/orbit10k/` verified against its nine SHA-256 manifest entries. All 10,000 original candidates retained unchanged. Output directory `.audit/phase5e1/reports/` is private and Git-ignored. The adapter outputs a checksummed v1.0 pending-only canonical question pack, mapping and screening JSON/CSV, coverage and reference records.

|Disposition|Count|
|---|---:|
|Structurally valid|10,000|
|Eligible with warnings for independent review/rehearsal|2,725|
|Quarantined|7,275|
|Requires correction|0|
|Rejected|0|

Eligible: Physics 1,403, Chemistry 1,322, Biology 0. Biology 5,000 quarantined for lack of independent source evidence. Other quarantined 2,275 have mapping limitations. Each candidate is Guided, unverified and pending independent review. No case is automatically approved. No identified exact existing bank collision. Parent families preserved.

## Repeatable preparation

```sh
ORBIT_ENV=test ORBIT_AI_MODE=off ORBIT_AI_STOP=1 .venv/bin/python manage.py prepare_orbit10k --stage .audit/content-staging/orbit10k --catalog db.sqlite3 --output .audit/phase5e1/reports
```

Catalog read uses SQLite read-only URI. The 10K pack contains no authenticated student data. The canonical pack strips review fields only at normal `study.imports.commit` boundary, validates the required source is unverified, retains original codes/families, primary/secondary concept mappings, explanations and original provenance label, and writes through bounded 250-row atomic batches. Identical byte replay reuses import batch digest. Interrupted replay resumes already committed batches without duplication. Changed version/mapping must be a controlled revision, not an overwrite. The service and command require test settings and disposable target.

## Measured imports

|Measurement|SQLite restored copy|PostgreSQL 17.12 disposable test|
|---|---:|---:|
|Eligible imported as Pending Guided|2,725|2,725|
|Original families|63|63|
|Batches|11|11|
|Initial elapsed seconds|0.851|0.888|
|Initial SQL queries|213|136|
|Identical replay seconds|0.040|0.043|
|Replay SQL queries|26|15|
|Process peak RSS (macOS bytes)|106,627,072|139,100,160|

SQLite copy size 2,506,752 → 6,782,976 bytes, 9 protected historical table fingerprints unchanged; personal DB SHA-256 matched. PG disposable DB size 12,433,075 → 16,930,483 bytes, Demo fixture and eligible-bank separation checked. Final pack batch digests match original rehearsal. Peak RSS includes Django/test process.

56 additional original gap lessons and 56 Guided draft MCQs prepared and rehearsed on restored SQLite. 0 structural import errors, repeated lesson ingest no duplicates; copy now 6,950,912 bytes. No gap placeholder deleted. Indexed SQLite count query (50 repetitions) median 0.0085 ms using the existing state/purpose/concept index. Native exact vector timings are in TESTING. All personal and cloud databases unchanged. For planning only, linear extrapolation of the 2,725-row incremental SQLite footprint suggests ~15.7 MB for 10,000 similar candidates, and ~16.5 MB on the tested PG layout; real payloads/index growth and approval/revision history can differ.

The standalone PG rehearsal uses `manage.py test intelligence.orbit10k_checks` with the existing verified loopback test settings. The management command `rehearse_orbit10k --pack .audit/phase5e1/reports/question_pack.json` is restricted to disposable targets and requires the catalog already present. Keep the staged reports out of Git. No persistent import authorization is conveyed by this rehearsal.
