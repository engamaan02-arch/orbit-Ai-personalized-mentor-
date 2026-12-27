"""Secure interactive setup for least-privilege academic staff roles.

Never prints or hardcodes passwords. Never elevates existing non-staff student accounts.
Preserves strict uploader != reviewer separation.
"""

import getpass

from django.contrib.auth.models import Group, Permission, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

UPLOADER_PERMS = (
    "view_question",
    "add_question",
    "add_academicsource",
    "view_syllabusversion",
    "add_syllabusversion",
    "add_syllabusnode",
    "add_dependency",
    "add_concept",
    "add_document",
    "add_generationrequest",
    "add_embedding",
)

REVIEWER_PERMS = (
    "view_question",
    "review_question",
    "review_coaching_mapping",
    "view_document",
    "review_document",
    "review_candidate",
    "view_questioncandidate",
)


class Command(BaseCommand):
    help = "Configure least-privilege content_uploader / academic_reviewer groups and optionally create one staff user interactively."

    def add_arguments(self, parser):
        parser.add_argument(
            "--role",
            choices=("groups-only", "uploader", "reviewer", "admin"),
            default="groups-only",
        )
        parser.add_argument("--username", type=str, default="")

    def handle(self, role, username, **kwargs):
        ug, _ = Group.objects.get_or_create(name="content_uploader")
        rg, _ = Group.objects.get_or_create(name="academic_reviewer")
        ug.permissions.set(Permission.objects.filter(codename__in=UPLOADER_PERMS))
        rg.permissions.set(Permission.objects.filter(codename__in=REVIEWER_PERMS))
        self.stdout.write(
            f"Groups configured: content_uploader ({ug.permissions.count()} perms), "
            f"academic_reviewer ({rg.permissions.count()} perms)."
        )
        if role == "groups-only":
            return

        name = username.strip()
        if not name:
            raise CommandError("Provide --username for role creation.")
        existing = User.objects.filter(username=name).first()
        if existing and not existing.is_staff:
            raise CommandError(
                f"Refusing to elevate existing non-staff account '{name}'. Choose a separate staff username."
            )
        if existing:
            raise CommandError(f"User '{name}' already exists.")

        pw1 = getpass.getpass(f"Password for new {role} '{name}': ")
        pw2 = getpass.getpass("Confirm password: ")
        if pw1 != pw2:
            raise CommandError("Passwords do not match.")
        try:
            validate_password(pw1)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        user = User.objects.create_user(
            username=name,
            password=pw1,
            is_staff=True,
            is_superuser=(role == "admin"),
        )
        if role == "uploader":
            user.groups.add(ug)
        elif role == "reviewer":
            user.groups.add(rg)
        self.stdout.write(
            f"Created least-privilege {role} account '{name}' (password not printed)."
        )
