"""Read-only inventory for the owner-authorized Ireland development project.

Run explicitly with python -m config.supabase_preflight. Never loaded by Django.
"""

import os
import re
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ".env.supabase-dev"
FIXED = {
    "ORBIT_ENV": "development",
    "ORBIT_DB": "postgres",
    "ORBIT_PG_MODE": "session",
    "ORBIT_PG_NAME": "postgres",
    "ORBIT_PG_PORT": "5432",
    "ORBIT_ALLOWED_HOSTS": "localhost,127.0.0.1",
}
REQUIRED = {
    "ORBIT_PROJECT_REF",
    "ORBIT_PG_HOST",
    "ORBIT_BOOTSTRAP_USER",
    "ORBIT_BOOTSTRAP_PASSWORD",
    "ORBIT_PG_CA",
    "DJANGO_SECRET_KEY",
}


class Refused(Exception):
    """Only constant, non-sensitive messages may leave this boundary."""


def parse(text, profile=None):
    if profile not in (None, "runtime", "migrator"):
        raise Refused("Invalid local profile.")
    required = (
        REQUIRED
        if not profile
        else (REQUIRED - {"ORBIT_BOOTSTRAP_USER", "ORBIT_BOOTSTRAP_PASSWORD"})
        | {"ORBIT_PG_USER", "ORBIT_PG_PASSWORD"}
    )
    values = {}
    for line in text.split("\n"):
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or key in values or key not in required | FIXED.keys():
            raise Refused("Unknown or duplicate field. Check the local template.")
        values[key] = value
    if any(values.get(k) != v for k, v in FIXED.items()):
        raise Refused("Expected the development Session endpoint and default database.")
    if any(not values.get(k) for k in required):
        raise Refused("Local bootstrap fields incomplete.")
    ref = values["ORBIT_PROJECT_REF"]
    if not re.fullmatch("[a-z0-9]{20}", ref) or (
        values["ORBIT_PG_USER"] != f"orbit_{profile}.{ref}"
        if profile
        else values["ORBIT_BOOTSTRAP_USER"] != "postgres." + ref
    ):
        raise Refused("Project ID and Session pooler administrator do not match.")
    if not re.fullmatch(
        r"aws-[0-9]+-eu-west-1\.pooler\.supabase\.com", values["ORBIT_PG_HOST"]
    ):
        raise Refused("Unexpected pooler endpoint. Recheck region and Session mode.")
    if len(values["DJANGO_SECRET_KEY"]) < 50:
        raise Refused("Dedicated signing key required.")
    return values


def read_private(profile=None):
    if profile not in (None, "runtime", "migrator"):
        raise Refused("Invalid local profile.")
    filename = FILE if not profile else ".env.supabase-" + profile
    if any(k.startswith("PG") for k in os.environ):
        raise Refused("Use a clean shell without inherited libpq variables.")
    if subprocess.run(
        ["git", "check-ignore", "-q", "--", filename], cwd=ROOT
    ).returncode:
        raise Refused("Local file must be ignored and untracked.")
    with os.fdopen(
        os.open(ROOT / filename, os.O_RDONLY | os.O_NOFOLLOW), "r", encoding="utf8"
    ) as f:
        meta = os.fstat(f.fileno())
        if (
            meta.st_uid != os.getuid()
            or stat.S_IMODE(meta.st_mode) != 0o600
            or not stat.S_ISREG(meta.st_mode)
            or meta.st_nlink != 1
        ):
            raise Refused("Expected a single owner-only 0600 file.")
        values = parse(f.read(), profile)
    ca = Path(values["ORBIT_PG_CA"])
    if not ca.is_absolute() or not ca.is_file() or not os.access(ca, os.R_OK):
        raise Refused("Trusted CA file missing or unreadable.")
    return values


def inspect_project(values):
    import socket
    from time import perf_counter

    import psycopg

    host = values["ORBIT_PG_HOST"]
    socket.getaddrinfo(host, 5432, type=socket.SOCK_STREAM)
    print("DNS resolved")
    start = perf_counter()
    with psycopg.connect(
        host=host,
        port=5432,
        dbname="postgres",
        user=values["ORBIT_BOOTSTRAP_USER"],
        password=values["ORBIT_BOOTSTRAP_PASSWORD"],
        sslmode="verify-full",
        sslrootcert=values["ORBIT_PG_CA"],
        gssencmode="disable",
        connect_timeout=8,
        prepare_threshold=None,
    ) as db:
        if not db.pgconn.ssl_in_use:
            raise Refused("TLS is required.")
        print(
            "TCP and verified TLS connected in ms",
            round(1000 * (perf_counter() - start)),
        )
        db.read_only = True
        with db.transaction():
            db.execute("SET TRANSACTION READ ONLY")
            db.execute("SET LOCAL statement_timeout = '8s'")
            name, role, pid, readonly = db.execute(
                "select current_database(),current_user,pg_backend_pid(),current_setting('transaction_read_only')"
            ).fetchone()
            if (name, role, readonly) != ("postgres", "postgres", "on"):
                raise Refused(
                    "Unexpected database, bootstrap role or transaction mode."
                )
            version = db.info.server_version
            if version < 140000:
                raise Refused("Unsupported PostgreSQL version.")
            create_role, create_schema, vector, occupied, other_tables = db.execute("""
              SELECT rolcreaterole,has_database_privilege(current_database(),'CREATE'),
              EXISTS (SELECT FROM pg_available_extensions WHERE name='vector'),
              EXISTS (SELECT FROM pg_namespace WHERE nspname='orbit') OR
                EXISTS (SELECT FROM pg_roles WHERE rolname IN ('orbit_runtime','orbit_migrator')),
              EXISTS (SELECT FROM pg_tables WHERE schemaname='public' AND
                 (tablename LIKE 'study_%' OR tablename IN ('django_migrations','auth_user')))
              FROM pg_roles WHERE rolname=current_user""").fetchone()
        with db.transaction():
            if db.execute("select pg_backend_pid()").fetchone()[0] != pid:
                raise Refused("Session backend changed.")
        print(
            "PostgreSQL version number",
            version,
            "session backend stable",
            "vector listed",
            vector,
            "role creation",
            create_role,
            "schema creation",
            create_schema,
        )
        if occupied or other_tables:
            raise Refused(
                "Existing application identifiers found. Inspect before provisioning."
            )
        if not create_role or not create_schema:
            raise Refused("Insufficient provisioning privileges.")
        print("No Orbit collision detected. Read-only preflight only.")


def main():
    try:
        inspect_project(read_private())
    except Refused as error:
        print(error, file=sys.stderr)
        return 1
    except Exception as error:
        print(
            "Preflight failed. Details suppressed.",
            type(error).__name__,
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
