# Database security boundaries

Django sessions, CSRF, staff review permissions and owner/workspace filters remain authoritative. The browser receives no database role, connection URL, signing secret or service key. Test and lab settings pin the address, role and database and reject remote fields and inherited libpq service, host address and options overrides. The test command rejects hosted and lab modes. The default runner checks the resolved target again before suite setup. Keep the local port dedicated to the disposable server. Never override the runner to point it at a shared environment.

## Role design for hosted acceptance

|Identity|Allowed operations|Restrictions|
|---|---|---|
|Administrator|Provision roles and the private orbit schema, configure exposure, audit and emergency recovery|Separate human-controlled credentials, no app traffic|
|Migrator|Own Orbit objects or assume the dedicated owner, apply approved migrations and post-migrate permissions|Release window only, no provider schema changes|
|Runtime|CONNECT, schema USAGE, necessary per-table DML and sequence USAGE|No ownership, DDL, TRUNCATE, role management, CREATEDB, BYPASSRLS or owner membership. Prevent direct ledger and schema writes|
|Backup and restore|Consistent read of approved objects, restore into a new restricted target using separately authorized privileges|Encrypted output, no unattended overwrite|
|Testing|CREATEDB on an entirely disposable loopback cluster|No managed project grants or secrets|

Configure trusted search_path to orbit for both logins in the chosen database. Leave pg_catalog implicitly searched first. Verify current_schema() and actual relation resolution after fresh logins, migrations and pooled reconnects. Remove public CREATE and check schema, table, sequence and function grants, ownership and role inheritance. Revoke privileges on Orbit objects from PUBLIC and any API roles such as anon and authenticated. Audit default privileges for the actual creating role before each release. Avoid blanket grants on future tables. Keep the Data API disabled, private schemas out of API exposure and realtime publication disabled for student records. Verify effective denials using non-owner connections. [Supabase Data API guidance](https://supabase.com/docs/guides/api/securing-your-api)

A shared SQL login identifies the service. Django must still enforce student and staff permissions on every access. RLS cannot infer the student from Django cookies. If a second layer is adopted, use trusted server-derived transaction-local identity, fail closed on missing context, test USING and WITH CHECK including parent relationships and negative cases, and test reuse across pooled sessions. Owners and BYPASSRLS require special care. No RLS deployment is claimed. [PostgreSQL row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html)

## Evidence and limits

In a rollback-only local administrator session, a temporary private schema owned by the lab role allowed a restricted role to insert and read a probe row. CREATE, DELETE and auth_user reads were denied to that probe, and a separate simulated browser role could not read the private table. Both probe roles disappeared on rollback. The probe deliberately had fewer grants than a real Django runtime. Managed roles, API visibility, production TLS, pooled identity and actual runtime grant coverage still require Phase 4C.1.

Keep generated credentials unique per environment in a secret manager or ignored mode-0600 files under a mode-0700 directory. Avoid command-line secrets, DSN logging, shell tracing and debug pages outside the local lab. Rotate on suspected exposure. Require HTTPS, appropriate CSRF origins, secure cookies, trusted hosts, verified proxy settings, monitored backups and production review before hosting. No service access is authorized by these instructions.

## Phase 4C.1 pre-migration checks

The owner authorized the existing synthetic development target. Bootstrap is separate from the application login. The read-only utility rejects tracked, linked, permissive, duplicate, unknown or missing configuration, mismatched project IDs, other regions, transaction mode and inherited libpq overrides. Connection failures suppress raw exceptions. It does not modify the database or grant any access.

In the loopback lab a rollback-only probe created a private schema and restricted non-login identities. A runtime probe could insert and select from an empty plan table clone using its sequence. CREATE, ledger reads and auth table reads were denied. A simulated API role could not read the plan table. Runtime flags for superuser, role creation, database creation and RLS bypass were false. The probe schema was absent after rollback. Real runtime needs separately reviewed authentication grants. This probe cannot establish hosted permissions.

Before hosted migration verify the project and role targets, no conflicting objects, validated trusted search paths, default privileges, effective PUBLIC and API role grants, role memberships, Data API status, extensions and publications. Check cross-owner and workspace denial via Django. Do not assume an RLS identity, pool isolation or an API exposure status from a PostgreSQL login alone. Disable direct API access to the schema even if RLS is later added. See [Supabase schema protection](https://supabase.com/docs/guides/api/securing-your-api).

## Verified hosted development permissions

The private orbit schema is administered separately from two NOINHERIT application logins. Both lack superuser, CREATEDB, CREATEROLE, replication, BYPASSRLS, database CREATE and public schema CREATE. New sessions require only orbit on the explicit search path. Migration DDL and ownership of the 39 tables and their sequences stay with orbit_migrator. The non-owner orbit_runtime cannot assume that role. Runtime DDL and reading django_migrations were rejected with insufficient privilege. Fresh Session pooler reconnects passed the target checks.

Runtime SELECT was scoped to 38 tables, INSERT to 20 and UPDATE to 13 tables plus auth_user.last_login only. DELETE is limited to sessions and daily overrides. Sequence USAGE covers 19 associated sequences. The application login cannot create auth users, update staff flags or grant itself reviewer permissions. An operator prepared the fixture accounts. Staff-only correction and draft graph simulations were performed inside rollback-only operator transactions. Do not assume all Django Admin actions are available under the restricted runtime login. Review any future grant per operation.

PUBLIC and the managed anon, authenticated, authenticator and service_role identities lack access to the private schema and its tables and sequences. No application publication was observed. The owner verified Data API OFF in the dashboard. An unauthenticated HTTP 401 alone cannot establish that setting. Authorization depends on Django ownership, role restrictions and schema isolation. No per-user RLS was installed. Keep all new tables private and review their grants explicitly.

Recovery used read-only transactions to compare the existing schema and all synthetic backup rows. The three local profiles sharing the development signing key were atomically replaced per file at mode 0600. The old signature and a tampered new payload were rejected. No signing values or DB passwords appear in these instructions.

## Phase 5A.1 development delta

Owner reconfirmed Data API OFF and development-only scope. Both guarded sessions used matching project references and verify-full TLS. The bootstrap login created only the dedicated orbit_vector namespace and installed pgvector 0.8.2 there. No schema CREATE granted to application logins. Both have USAGE. PUBLIC and API identities were checked for access denial. The private orbit search path stays unchanged. Application schema now has 45 tables, with runtime SELECT on 44 excluding django_migrations. See [AI grants](AI_SECURITY.md). No direct API or per-user RLS changes.
