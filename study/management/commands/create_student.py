"""Secure interactive administrator provisioning for isolated non-staff student accounts.

Supports owner-authorized private pilot accounts (e.g., Amaan testing, Areeba prep)
without email delivery. NEVER hardcodes passwords, NEVER prints passwords, NEVER
elevates staff/superuser privileges, and NEVER falsely marks email_verified=True.
"""

from __future__ import annotations

from getpass import getpass

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from study.auth_service import normalize_email
from study.models import AccountSecurity, Profile, StudentOnboarding


class Command(BaseCommand):
    help = (
        "Interactively create an isolated, non-staff, owner-authorized student account "
        "with AccountSecurity (email_verified=False), Profile, and StudentOnboarding (step 1)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            type=str,
            default="student",
            help="Unique login username (no spaces).",
        )
        parser.add_argument(
            "--name",
            type=str,
            default="",
            help="Display name shown inside Orbit.",
        )
        parser.add_argument(
            "--email",
            type=str,
            default="",
            help="Optional email identifier (stored unverified; never falsely marked verified).",
        )
        parser.add_argument(
            "--language",
            choices=("English", "Hindi", "Hinglish"),
            default="Hinglish",
        )
        parser.add_argument(
            "--enable-preview",
            action="store_true",
            help="Explicitly grant isolated Private Preview access (default disabled/fail-closed).",
        )

    def handle(
        self,
        *,
        username: str,
        name: str,
        email: str,
        language: str,
        enable_preview: bool,
        **kwargs,
    ):
        uname = (username or "").strip()
        if not uname or " " in uname or len(uname) > 150:
            raise CommandError("Provide a valid username without spaces (1-150 chars).")
        if User.objects.filter(username=uname).exists():
            raise CommandError(
                f"User '{uname}' already exists. Refusing to overwrite or elevate. "
                f"Use manage.py changepassword {uname} to rotate its password."
            )

        norm_email = ""
        if email.strip():
            try:
                norm_email = normalize_email(email)
            except ValidationError as exc:
                raise CommandError(" ".join(exc.messages)) from exc
            if (
                AccountSecurity.objects.filter(normalized_email=norm_email).exists()
                or User.objects.filter(email__iexact=norm_email).exists()
            ):
                raise CommandError("An account with this email already exists.")

        display_name = (name or uname).strip()[:60]
        pw1 = getpass(f"Private password for student '{uname}': ")
        dummy = User(username=uname, email=norm_email, first_name=display_name[:30])
        try:
            validate_password(pw1, dummy)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        if pw1 != getpass("Repeat password: "):
            raise CommandError("Passwords do not match.")

        now_ts = timezone.now()
        with transaction.atomic():
            user = User.objects.create_user(
                username=uname,
                email=norm_email,
                password=pw1,
                first_name=display_name[:30],
                is_staff=False,
                is_superuser=False,
                is_active=True,
            )
            AccountSecurity.objects.create(
                user=user,
                normalized_email=norm_email or None,
                email_verified=False,  # Owner-authorized; never falsely claim email verified!
                preview_enabled=bool(enable_preview),
                preview_granted_at=now_ts if enable_preview else None,
            )
            Profile.objects.create(
                user=user,
                name=display_name,
                language=language,
                minutes=60,
            )
            StudentOnboarding.objects.create(
                user=user,
                current_step=1,
                completed_steps=[],
            )

        self.stdout.write(
            f"Created isolated non-staff student '{uname}' "
            f"(name='{display_name}', preview={'enabled' if enable_preview else 'disabled'}, "
            f"email_verified=False, onboarding=step 1, password not printed)."
        )
