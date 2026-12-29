"""Permanent fail-closed test database isolation guard.

Refuses destructive or synthetic test execution whenever the resolved database target
points at the owner's personal db.sqlite3 or any hosted Supabase / production database.
"""

from __future__ import annotations

from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

FORBIDDEN_HOST_MARKERS = (
    "supabase.co",
    "supabase.com",
    "pooler.supabase.com",
)


def assert_isolated_test_database(
    db_config: dict,
    base_dir: Path,
    *,
    env: dict | None = None,
    label: str = "test execution",
) -> None:
    """Raise ImproperlyConfigured if db_config resolves to personal SQLite or hosted Supabase."""
    engine = str(db_config.get("ENGINE") or "").lower()
    raw_name = str(db_config.get("NAME") or "").strip()
    host = str(db_config.get("HOST") or "").strip().lower()
    stage = str((env or {}).get("ORBIT_ENV") or "").strip().lower()

    if stage == "production":
        raise ImproperlyConfigured(
            f"Refusing {label}: ORBIT_ENV=production cannot run synthetic tests."
        )

    if "sqlite" in engine:
        if raw_name == ":memory:" or raw_name.startswith("file:memorydb"):
            return
        if not raw_name:
            raise ImproperlyConfigured(f"Refusing {label}: empty SQLite database name.")
        personal = (Path(base_dir) / "db.sqlite3").resolve()
        resolved = Path(raw_name).resolve()
        if resolved == personal:
            raise ImproperlyConfigured(
                f"Refusing {label}: resolved SQLite DB is the personal database ({personal})."
            )
        return

    if any(marker in host for marker in FORBIDDEN_HOST_MARKERS):
        raise ImproperlyConfigured(
            f"Refusing {label}: resolved PostgreSQL host ({host}) is a hosted Supabase database."
        )
    if stage in {"development", "production"}:
        raise ImproperlyConfigured(
            f"Refusing {label}: ORBIT_ENV={stage} is a hosted environment."
        )
