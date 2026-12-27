# Phase 4C.0 · PostgreSQL compatibility audit

**Phase 4C update** Local PostgreSQL 17.12 and SQLite passed [offline acceptance](TESTING.md). [Phase 4C.1](TESTING.md) subsequently verified the hosted development schema. The following findings describe the earlier 4C.0 baseline.

**Original decision** Proceed to isolated engineering. Evidence is source inspection and read-only SQLite catalog queries. The recorded 4B.1 baseline is 172 Django and nine Chrome passes on SQLite. No suite was rerun.

## Current inventory

- config/settings.py configures Django 5.2.20 with one SQLite database at BASE_DIR/db.sqlite3 and IMMEDIATE transactions. DEBUG is true, hosts are loopback only. The sample environment exposes DJANGO_SECRET_KEY and REVIEW_DAYS. The local key fallback is unsuitable for cloud settings. Django auth, database sessions, login middleware, CSRF and staff permissions are in use.
- 27 concrete study models plus abstract Dated. The database has 39 application and framework tables excluding SQLite internals. 29 belong to study, including the two automatic Question relations for prerequisites and secondary concepts. The study tables have 42 foreign key entries and 83 catalog indexes including SQLite autoindexes. Two indexes are partial. Compare logical constraints across engines, not physical index totals.
- All 11 numbered study files match the ledger through 0011_coaching. Framework rows comprise admin 3, auth 12, contenttypes 2 and sessions 1, for 29 applied migrations overall. No later study file. No claim about the state of any PostgreSQL instance.
- User anchors Profile, availability, attempts, diagnostic sessions, plans and enrollments. Attempts reference delivered and effective question versions, optional mistake targets, diagnostic items and learning events. Questions link sources and stable concept codes. Syllabus versions bind placements and dependency edges. Plans retain snapshots alongside requirement keys and linked attempts. Enrollments own activities and history. Preserve corrections, grades, reviewer decisions and policy identifiers.
- Searches found ORM operations in normal study services. SQLite-specific backup calls and PRAGMAs occur in tooling and tests. Historical migrations 0002, 0003, 0005 and 0008 contain Python data operations.

## Confirmed portability blockers by inspection

|Severity|Evidence|Phase 4C action|
|---|---|---|
|High|SQLite backend and transaction_mode in config/settings.py. requirements.txt contains no PostgreSQL driver.|Add explicit backend branches and a tested Psycopg 3 dependency. Omit SQLite options for PostgreSQL.|
|High|study/regrade.py:178 locks attempts while joining nullable Attempt.target (study/models.py:381). PostgreSQL rejects a FOR UPDATE lock covering this outer join.|Lock attempts alone, then lock referenced mistake rows separately in a stable order before changes. Retain attempts with null targets. Test both paths, conflicting submissions and rollback. See [Django locking rules](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update).|
|High for acceptance|study/tests.py uses connection.connection.backup and SQLite PRAGMAs. study/test_upgrade.py and benchmark entry points assume a database named :memory:. Changing NAME alone cannot create an in-memory PostgreSQL database.|Pin those tools to an asserted SQLite engine before connecting. Supply equivalent PostgreSQL restore and upgrade tests on an explicitly disposable database. Report each backend's coverage separately.|

## Risks requiring PostgreSQL execution

|Severity|Reason and verification|
|---|---|
|High · concurrency|SQLite IMMEDIATE serializes writers. PostgreSQL READ COMMITTED permits interleaving. Atomic blocks alone cannot lock missing rows. Race duplicate quiz submissions, open assessments, paused diagnostics, case-insensitive enrollment creation, import, preview acceptance and work events using separate connections and TransactionTestCase. Lock stable owner or parent rows, use revision comparisons and database uniqueness. Catch conflicts outside aborted transactions. Check consistent session, attempt, question and issue lock ordering.|
|High · migration history|0005 backfills before further schema operations. 0008 updates parked attempts before adding a constraint. Populated PostgreSQL histories could expose pending trigger events or pre-existing duplicates. Test clean replay and populated predecessor upgrades. Preserve released history and document any required migration strategy separately.|
|High · ownership|Demo, Reviewed and Independent share tables. Some records derive scope via parents, and exposure and active assessment constraints intentionally span workspaces. Test direct IDs, related joins, staff routes, exports, caches and stale sessions. Preserve one active assessment and one open diagnostic semantics.|
|High · IDs and integrity|BigAutoField default coexists with string primary keys on Concept, AcademicSource and SyllabusVersion. Verify integer ranges, max lengths, FK ordering, nulls, through tables, deletion semantics and sequence next values. Never assume framework permission IDs match.|
|Medium · JSON|23 JSONField declarations include options, policies, snapshots, mappings and history. PostgreSQL jsonb can normalize key order and reject invalid Unicode or numeric values. Compare typed data, arrays in order, JSON null vs SQL NULL, key lookups, signable digests and stale previews. Reject invalid numbers before transfer.|
|Medium · time and precision|USE_TZ true, Asia/Kolkata. Convert SQLite dates using Django field semantics. Compare UTC instants, local day filters, midnight spans, offsets, microseconds and delayed reviews. No study DecimalField was found. Preserve integer marks and minutes exactly. DiagnosticItem.seconds uses floating point, check boundary rounding and tolerances.|
|Medium · query and index behavior|Check text collation, Unicode case folding, exact vs iexact, trailing spaces, nullable sorting and ties. Enrollment view uses iexact while its unique constraint uses raw strings. Preflight collisions before adding normalized uniqueness. Exercise conditional unique indexes, checks and large IN and bulk writes. Review plans for owner, date and workspace filters on synthetic data before adding indexes.|

The [migration plan](CLOUD_DATABASE_MIGRATION_PLAN.md) defines acceptance. [Django database notes](https://docs.djangoproject.com/en/5.2/ref/databases/) cover backend and pooling differences.

## Phase 4C disposition

The [environment selector](../config/database.py) and optional requirements-postgres.txt isolate SQLite options from Psycopg. The resolved runner guard checks the target before test setup. Standalone SQLite benchmarks and the legacy migration subprocess explicitly require in-memory SQLite. Regrade now locks attempts and related issues separately. Owner locks close the reproduced concurrent first-start race without relaxing fresh_family or single_active. The same parent protects first plan acceptance and course creation. See [architecture](ARCHITECTURE.md).

All existing migrations replayed locally. The populated predecessor test covered a legacy question reference and an unfinished paused attempt. No released migration edits were required. JSON null, ordered array lookup, a microsecond instant at Kolkata midnight, ASCII exact and insensitive matching, uniqueness rollback, sequences and FK checks passed. No study DecimalField requires conversion. UTF8 with C collation does not establish parity for every managed collation or Unicode normalization. Inspect actual data and managed version before any transfer. The [remaining risks](KNOWN_ISSUES.md) include permission, concurrency and recovery limits.
