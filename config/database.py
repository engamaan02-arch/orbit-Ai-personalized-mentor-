"""Select a single explicit Django target before any database access."""

import re

from django.core.exceptions import ImproperlyConfigured

from .pg_ca import ensure_ca_cert
from .test_guard import assert_isolated_test_database

HOSTED = {"development", "production"}


def database(env, base, *, testing=False):
    def require(name):
        value = env.get("ORBIT_" + name)
        if not value or not value.strip():
            raise ImproperlyConfigured(f"Missing ORBIT_{name}")
        return value

    stage = env.get("ORBIT_ENV", "local")
    engine = env.get("ORBIT_DB", "sqlite")
    if stage not in HOSTED | {"local", "test", "lab"}:
        raise ImproperlyConfigured("Unknown ORBIT_ENV")
    if testing and stage not in {"local", "test"}:
        raise ImproperlyConfigured("Use ORBIT_ENV=test for PostgreSQL tests")
    if engine == "sqlite" and stage in {"local", "test"}:
        if any(key.startswith("ORBIT_PG_") for key in env):
            raise ImproperlyConfigured("Remove PostgreSQL configuration for SQLite")
        cfg = {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:" if testing or stage == "test" else base / "db.sqlite3",
            "OPTIONS": {"transaction_mode": "IMMEDIATE"},
        }
        if testing or stage == "test":
            assert_isolated_test_database(cfg, base, env=env)
        return cfg
    if engine != "postgres" or stage == "local":
        raise ImproperlyConfigured("Select an explicit PostgreSQL environment")
    if any(
        env.get(k) for k in ("PGSERVICE", "PGHOSTADDR", "PGOPTIONS", "PGSERVICEFILE")
    ):
        raise ImproperlyConfigured("Remove inherited libpq connection overrides")
    options = {"connect_timeout": 5, "gssencmode": "disable"}
    if stage in {"lab", "test"}:
        if any(k.startswith("ORBIT_PG_") and k != "ORBIT_PG_PASSWORD" for k in env):
            raise ImproperlyConfigured("Local lab only accepts ORBIT_PG_PASSWORD")
        host, port, name, user = "127.0.0.1", 55432, "orbit_lab", "orbit_lab"
        options.update(sslmode="disable", hostaddr=host)
    else:
        host, name, user = (require(k) for k in ("PG_HOST", "PG_NAME", "PG_USER"))
        port = require("PG_PORT")
        cert = ensure_ca_cert(env)
        if (
            not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host)
            or not port.isdecimal()
            or not 1 <= int(port) <= 65535
            or (require("PG_MODE") == "session" and int(port) == 6543)
            or not cert.is_absolute()
            or not cert.is_file()
            or require("PG_MODE") not in {"direct", "session"}
            or user.split(".")[0].lower()
            in {"postgres", "service_role", "supabase_admin"}
            or "=" in name
            or "://" in name
        ):
            raise ImproperlyConfigured(
                "Invalid hosted database target, role, mode or CA"
            )
        options.update(sslmode="verify-full", sslrootcert=str(cert))
    return {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": host,
        "PORT": port,
        "USER": user,
        "NAME": name,
        "PASSWORD": require("PG_PASSWORD"),
        "CONN_MAX_AGE": 0,
        "OPTIONS": options,
        "TEST": {"NAME": "test_orbit_lab"},
    }
