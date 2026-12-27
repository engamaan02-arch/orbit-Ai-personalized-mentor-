"""Opt-in, development-only settings. Never use the bootstrap account here."""

import os
import sys

from django.core.exceptions import ImproperlyConfigured
from django.db.backends.signals import connection_created

from .supabase_preflight import read_private

profile = os.getenv("ORBIT_PROFILE", "runtime")
if (
    profile not in {"runtime", "migrator"}
    or (
        sys.argv[1:2]
        and sys.argv[1]
        in {
            "test",
            "flush",
            "loaddata",
            "seed_demo",
            "dbshell",
            "dumpdata",
            "sqlflush",
            "createsuperuser",
        }
    )
    or (profile == "migrator" and sys.argv[1:2] == ["runserver"])
    or (profile == "runtime" and sys.argv[1:2] == ["migrate"])
):
    raise ImproperlyConfigured("Unsupported command or development profile.")
if any(
    k.startswith("ORBIT_PG_")
    or k
    in (
        "ORBIT_DB",
        "ORBIT_ENV",
        "DJANGO_SECRET_KEY",
        "ORBIT_PROJECT_REF",
        "ORBIT_ALLOWED_HOSTS",
    )
    for k in os.environ
):
    raise ImproperlyConfigured(
        "Start in a fresh shell without other database or signing configuration."
    )
if "config.settings" in sys.modules:
    raise ImproperlyConfigured("Select the hosted module before Django setup.")
# Restrict secrets to Django settings. Do not pass them to child processes.
_values = read_private(profile)
try:
    os.environ.update(_values)
    from .settings import *  # noqa: F403
finally:
    for _key in _values:
        os.environ.pop(_key, None)
    del _values


def verify_connection(sender, connection, **kwargs):
    if (
        connection.vendor != "postgresql"
        or connection.alias != "default"
        or not connection.connection.pgconn.ssl_in_use
    ):
        connection.close()
        raise ImproperlyConfigured("Unexpected database connection.")
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
             SELECT current_database()='postgres',current_user=%s,
                current_schema()='orbit',current_schemas(false)=ARRAY['orbit']::name[],
                NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls OR rolreplication),
                has_schema_privilege('orbit','CREATE')=%s,
                NOT has_schema_privilege('public','CREATE'),
                NOT has_database_privilege(current_database(),'CREATE'),
                NOT EXISTS (SELECT FROM pg_namespace n CROSS JOIN LATERAL aclexplode(n.nspacl) a
                    WHERE n.nspname='orbit' AND a.grantee=0),
                (current_user='orbit_migrator' OR NOT pg_has_role('orbit_migrator','MEMBER')),
                NOT EXISTS (SELECT FROM pg_roles WHERE rolname IN
                ('anon','authenticated','authenticator','service_role') AND
                has_schema_privilege(oid,'orbit','USAGE'))
             FROM pg_roles WHERE rolname=current_user""",
                ["orbit_" + profile, profile == "migrator"],
            )
            checks = cursor.fetchone()
            if not checks or not all(checks):
                raise ImproperlyConfigured("Development role or schema guard failed.")
    except Exception:
        connection.close()
        raise


connection_created.connect(
    verify_connection, weak=False, dispatch_uid="orbit.verify_development"
)
