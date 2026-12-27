"""Check the resolved target even when tests are invoked via call_command."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test.runner import DiscoverRunner


def guard_test_target(stage, db):
    if db["ENGINE"] == "django.db.backends.sqlite3":
        if (
            stage in ("test", "local")
            and db["NAME"] == ":memory:"
            and db.get("TEST", {}).get("NAME") in (None, ":memory:")
        ):
            return
    elif (
        db["ENGINE"] == "django.db.backends.postgresql"
        and stage == "test"
        and db["HOST"] == db["OPTIONS"].get("hostaddr") == "127.0.0.1"
        and str(db["PORT"]) == "55432"
        and db["USER"] == db["NAME"] == "orbit_lab"
        and db["TEST"]["NAME"] == "test_orbit_lab"
    ):
        return
    raise ImproperlyConfigured(
        "Tests require in-memory SQLite or the designated local PostgreSQL test cluster"
    )


class IsolatedRunner(DiscoverRunner):
    def run_tests(self, *args, **kwargs):
        if set(settings.DATABASES) != {"default"}:
            raise ImproperlyConfigured("Unexpected extra database in test settings")
        guard_test_target(settings.ORBIT_ENV, settings.DATABASES["default"])
        return super().run_tests(*args, **kwargs)
