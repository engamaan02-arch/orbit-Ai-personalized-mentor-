# PostgreSQL offline setup · Phase 4C

Django keeps one default connection. Check [target and role boundaries](DATABASE_SECURITY.md) first. No hosted login is needed for any command here.

|Environment|Selection|Destination|
|---|---|---|
|Local|Unset Orbit database variables|Original db.sqlite3, IMMEDIATE writes. The test command uses memory.|
|SQLite tests|ORBIT_ENV=test, ORBIT_DB=sqlite|Memory only. Remove all ORBIT_PG_* variables.|
|PostgreSQL lab|ORBIT_ENV=lab, ORBIT_DB=postgres|Only orbit_lab on 127.0.0.1 port 55432|
|PostgreSQL tests|ORBIT_ENV=test, ORBIT_DB=postgres|Same disposable server. Django creates test_orbit_lab and removes it at teardown.|
|Hosted|development or production, explicit postgres|Separate secrets and environments. See [manual setup](SUPABASE_SETUP.md). Development verified for synthetic use via config.supabase_settings. Production excluded.|

There is no dotenv loader. Inject only the relevant fields from [.env.postgres.example](../.env.postgres.example) into one process or a private subshell. Never repurpose orbit_lab or test_orbit_lab for persistent data. ORBIT_ENV=test chooses lab credentials for PostgreSQL. Only the Django test runner switches to the test database. Never run migrate as a test or use a port forward to this endpoint.

## Requirements

Use the README virtual environment. SQLite needs only the original packages. Install the optional driver with `python -m pip install -r requirements-postgres.txt`. The tested wheel is psycopg[binary] 3.3.11 on CPython 3.14.6 macOS ARM64, Django 5.2.20 and PostgreSQL 17.12. See [Django compatibility](https://docs.djangoproject.com/en/5.2/ref/databases/). Install requirements-browser.txt for the separate Chrome cases.

1. Provision a **new disposable local cluster** with a private directory, UTF8, a recorded collation, SCRAM authentication and loopback only on port 55432. Verify the owner and cluster path before writing. No remote forwarding, personal data or mounted backups. A dedicated container with only this loopback port published is another option. Use a supported matching server major and confirm the hosted major later.
2. On this cluster only, use its administrator to create login orbit_lab with CREATEDB, NOSUPERUSER, NOCREATEROLE and NOBYPASSRLS. Set its generated password through a private prompt. Create empty database orbit_lab owned by that login. The role must be able to connect to postgres for Django test database creation. Never reuse the role in hosted environments.
3. Inject ORBIT_PG_PASSWORD privately. Do not put a password or credential URI in shell history. Run from the repo root with the virtualenv active. Stop if the test database already exists unexpectedly. Do not suppress the replacement prompt.

```sh
(
  set -e
  export ORBIT_DB=postgres ORBIT_ENV=lab
  python manage.py check --database default
  python manage.py migrate --plan
  python manage.py migrate
  python manage.py showmigrations study
  python manage.py makemigrations --check --dry-run
  export ORBIT_ENV=test
  python manage.py test
  python manage.py test study.browser_checks
  python manage.py test study.postgres_checks
  python manage.py test study.postgres_benchmark
)
```

For SQLite use a clean shell with no PostgreSQL variables and run `ORBIT_ENV=test python manage.py test` and `ORBIT_ENV=test python manage.py test study.browser_checks`. The standalone SQLite benchmark and legacy upgrade entry points require a fresh Python process. They select in-memory SQLite before Django setup.

## Local acceptance host

Docker Desktop could not sustain a daemon. The disposable lab used the ARM64 package @embedded-postgres/darwin-arm64 17.12.0-beta.19 extracted without package scripts under ignored .audit/pg4c. PostgreSQL reports 17.12. This is a local test tool, excluded from deployment and application dependencies. No system service was installed. The local server uses C collation, SCRAM and no TCP TLS. Treat the folder including local keys and logs as private.

For this existing lab only, check the local port is free and the data directory belongs to the rehearsal. In a clean shell use the commands below with the checks above. Disable shell tracing. Do not share the local key files.

```sh
lab="$PWD/.audit/pg4c"
"$lab/package/native/bin/pg_ctl" -D "$lab/data" -l "$lab/pg.log" -o "-h 127.0.0.1 -p 55432 -k $lab" -w start
export ORBIT_PG_PASSWORD="$(cat "$lab/lab.key")"
# Run PostgreSQL checks in the subshell above.
unset ORBIT_PG_PASSWORD
"$lab/package/native/bin/pg_ctl" -D "$lab/data" -m fast -w stop
```

Only the disposable test database is subject to automatic teardown. Keep recovery artifacts and any unrecognized cluster intact. See [recovery](CLOUD_DATABASE_MIGRATION_PLAN.md).

## Phase 4C.1 local extension

With the verified disposable PostgreSQL test environment above, use `python manage.py test study.postgres_checks study.postgres_recovery`. The second module restores an application-level logical backup into a new private schema inside the test database. Never run the test runner or the recovery class against the persistent development project. The [hosted preflight](SUPABASE_SETUP.md) is a separate operator step.

## Local native test · 5A.1

Only in the project-private 17.12 cluster, the [official pgvector v0.8.2](https://github.com/pgvector/pgvector/tree/v0.8.2) sources were built with the existing PostgreSQL 17 headers and Apple tooling. Control, SQL and bundle were placed in the ignored private distribution. No system install or parent database extension was needed. After verifying the loopback lab and test database vacancy, use the guarded PostgreSQL test environment above with `ORBIT_NATIVE_TEST=1 python manage.py test intelligence.native_checks` as a separate command. It requires this lab's owner-only admin.key for provisioning solely in test_orbit_lab, checks cluster path and database identity and uses the ordinary test login for the scenario. Never set it on hosted profiles. The test runner disposes of the entire isolated test database. The lab was stopped after acceptance.
