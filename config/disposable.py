"""Private in-memory SQLite for standalone benchmarks and upgrade rehearsal."""

import os

from django.conf import settings


def use_memory():
    if settings.configured:
        raise RuntimeError("Run this fixture in a fresh Python process")
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings", ORBIT_ENV="test", ORBIT_DB="sqlite"
    )
    for key in list(os.environ):
        if key.startswith("ORBIT_PG_"):
            del os.environ[key]
    if (
        settings.DATABASES["default"]["NAME"] != ":memory:"
        or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3"
    ):
        raise RuntimeError("In-memory SQLite required")
