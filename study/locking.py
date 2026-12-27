"""Use a stable parent even when a student's first child row doesn't exist yet."""

from django.contrib.auth import get_user_model
from django.db import connection


def lock_student(user):
    """Call first inside atomic, before child locks. SQLite already uses IMMEDIATE."""
    if connection.features.has_select_for_update:
        get_user_model().objects.select_for_update().only("pk").get(pk=user.pk)
