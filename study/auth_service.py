"""Secure email-based auth, private invites, verification, and password recovery.

Uses Django's native auth, password hashing, validators, and mail backend.
Never stores raw verification/reset tokens or invite codes in the database.
Never assigns staff/reviewer privileges during student registration.
"""

from __future__ import annotations

import hashlib
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import (
    AccountSecurity,
    EmailToken,
    Profile,
    RegistrationInvite,
    StudentOnboarding,
)

# Bounded in-memory sliding-window rate limiter (per process, zero external deps).
_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def rate_allow(scope: str, key: str, *, limit: int = 10, window_s: int = 300) -> bool:
    """Return True if the action is within rate limit, False otherwise."""
    now_t = time.monotonic()
    bucket_key = f"{scope}:{key or 'anon'}"
    with _RATE_LOCK:
        q = _RATE_BUCKETS[bucket_key]
        cutoff = now_t - window_s
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now_t)
        return True


def reset_rate_limits() -> None:
    """Clear in-memory buckets (test helper)."""
    with _RATE_LOCK:
        _RATE_BUCKETS.clear()


def normalize_email(raw: str) -> str:
    email = (raw or "").strip().lower()
    validate_email(email)
    return email


def sha256_hex(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def registration_mode() -> str:
    mode = (
        str(getattr(settings, "ORBIT_REGISTRATION_MODE", "invite_only")).strip().lower()
    )
    return mode if mode in {"invite_only", "open", "disabled"} else "invite_only"


def is_local_email_backend() -> bool:
    backend = str(getattr(settings, "EMAIL_BACKEND", ""))
    return any(k in backend for k in ("locmem", "console", "filebased", "dummy"))


def find_user_by_identifier(identifier: str) -> User | None:
    """Resolve either normalized email or legacy Django username safely."""
    raw = (identifier or "").strip()
    if not raw:
        return None
    if "@" in raw:
        norm = raw.lower()
        sec = (
            AccountSecurity.objects.select_related("user")
            .filter(normalized_email=norm)
            .first()
        )
        if sec:
            return sec.user
        return User.objects.filter(email__iexact=norm).first()
    return User.objects.filter(username=raw).first()


def create_invite(
    *,
    created_by: User,
    label: str = "",
    allowed_email: str = "",
    valid_days: int = 14,
) -> tuple[RegistrationInvite, str]:
    """Create a single-use private invite. Returns (record, raw_code_shown_once)."""
    if not created_by.is_staff:
        raise ValidationError("Only staff can issue registration invites.")
    norm_allowed = normalize_email(allowed_email) if allowed_email.strip() else ""
    raw_code = secrets.token_urlsafe(18)
    invite = RegistrationInvite.objects.create(
        code_hash=sha256_hex(raw_code),
        label=(label or "").strip()[:100],
        allowed_email=norm_allowed,
        created_by=created_by,
        expires_at=timezone.now() + timedelta(days=max(1, min(90, int(valid_days)))),
    )
    return invite, raw_code


def _valid_invite(raw_code: str, email: str) -> RegistrationInvite:
    code = (raw_code or "").strip()
    if not code:
        raise ValidationError("An invite code is required for private registration.")
    invite = (
        RegistrationInvite.objects.select_for_update()
        .filter(code_hash=sha256_hex(code))
        .first()
    )
    if not invite or invite.revoked or invite.used_at is not None:
        raise ValidationError("This invite code is invalid or has already been used.")
    if invite.expires_at <= timezone.now():
        raise ValidationError("This invite code has expired.")
    if invite.allowed_email and invite.allowed_email.lower() != email:
        raise ValidationError("This invite code is reserved for another email address.")
    return invite


def issue_email_token(user: User, purpose: str) -> str:
    """Create a single-use expiring token, invalidating prior unused ones for same purpose."""
    hours = (
        int(getattr(settings, "ORBIT_EMAIL_VERIFY_HOURS", 24))
        if purpose == "verify"
        else int(getattr(settings, "ORBIT_PASSWORD_RESET_HOURS", 1))
    )
    raw = secrets.token_urlsafe(32)
    with transaction.atomic():
        EmailToken.objects.filter(
            user=user, purpose=purpose, used_at__isnull=True
        ).update(used_at=timezone.now())
        EmailToken.objects.create(
            user=user,
            purpose=purpose,
            token_hash=sha256_hex(raw),
            expires_at=timezone.now() + timedelta(hours=hours),
        )
    return raw


def send_verification_email(user: User, email: str, verify_url_builder) -> bool:
    """Send verification link via configured Django EMAIL_BACKEND. Returns True if dispatched."""
    raw = issue_email_token(user, "verify")
    link = verify_url_builder(raw)
    hours = int(getattr(settings, "ORBIT_EMAIL_VERIFY_HOURS", 24))
    send_mail(
        subject="Verify your Orbit NEET email",
        message=(
            "Welcome to Orbit NEET 2027.\n\n"
            f"Confirm your email address using this single-use link (expires in {hours}h):\n"
            f"{link}\n\n"
            "If you did not create this account, you can ignore this message."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
    AccountSecurity.objects.filter(user=user).update(
        last_verification_sent=timezone.now()
    )
    return True


def send_password_reset_email(email: str, reset_url_builder) -> bool:
    """Dispatch reset link if account exists; never leaks existence to caller."""
    user = find_user_by_identifier(email)
    if not user or not user.is_active:
        return False
    sec = getattr(user, "security", None)
    dest = (sec.normalized_email if sec and sec.normalized_email else user.email) or ""
    if not dest:
        return False
    raw = issue_email_token(user, "reset")
    link = reset_url_builder(raw)
    hours = int(getattr(settings, "ORBIT_PASSWORD_RESET_HOURS", 1))
    send_mail(
        subject="Reset your Orbit NEET password",
        message=(
            "A password reset was requested for your Orbit NEET account.\n\n"
            f"Use this single-use link (expires in {hours}h):\n"
            f"{link}\n\n"
            "If you did not request this, ignore this message — your password stays unchanged."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[dest],
        fail_silently=False,
    )
    return True


def consume_email_token(raw_token: str, purpose: str) -> User:
    """Atomically verify and consume a single-use SHA-256 token."""
    tok_raw = (raw_token or "").strip()
    if not tok_raw:
        raise ValidationError("Invalid verification link.")
    with transaction.atomic():
        tok = (
            EmailToken.objects.select_for_update()
            .select_related("user")
            .filter(token_hash=sha256_hex(tok_raw), purpose=purpose)
            .first()
        )
        if not tok:
            raise ValidationError("This link is invalid.")
        if tok.used_at is not None:
            raise ValidationError("This link has already been used.")
        if tok.expires_at <= timezone.now():
            raise ValidationError("This link has expired. Please request a new one.")
        tok.used_at = timezone.now()
        tok.save(update_fields=["used_at"])
        if purpose == "verify":
            AccountSecurity.objects.filter(user=tok.user).update(
                email_verified=True, verified_at=timezone.now()
            )
        return tok.user


def register_student(
    *,
    full_name: str,
    email: str,
    password: str,
    password_confirm: str,
    accept_policies: bool,
    invite_code: str = "",
) -> User:
    """Register a private student account safely with ZERO staff/reviewer privileges."""
    mode = registration_mode()
    if mode == "disabled":
        raise ValidationError("New registrations are currently disabled.")

    name = (full_name or "").strip()
    if not name or len(name) > 60:
        raise ValidationError("Enter your full name (1–60 characters).")
    norm_email = normalize_email(email)
    if not accept_policies:
        raise ValidationError("Please acknowledge the Privacy Policy and Terms.")
    if password != password_confirm:
        raise ValidationError("Passwords do not match.")

    # Provisional user object for similarity validator (never saved on error).
    dummy = User(username=norm_email.split("@")[0], email=norm_email, first_name=name)
    validate_password(password, user=dummy)

    with transaction.atomic():
        invite = None
        if mode == "invite_only":
            invite = _valid_invite(invite_code, norm_email)

        if (
            AccountSecurity.objects.filter(normalized_email=norm_email).exists()
            or User.objects.filter(email__iexact=norm_email).exists()
        ):
            raise ValidationError("An account with this email already exists.")

        # Internal non-personal technical username; students always sign in by email.
        username = f"u_{sha256_hex(norm_email)[:12]}_{secrets.token_hex(2)}"
        try:
            user = User.objects.create_user(
                username=username,
                email=norm_email,
                password=password,
                first_name=name[:30],
                is_staff=False,
                is_superuser=False,
            )
        except IntegrityError as exc:
            raise ValidationError("An account with this email already exists.") from exc

        now_ts = timezone.now()
        AccountSecurity.objects.create(
            user=user,
            normalized_email=norm_email,
            email_verified=False,
            terms_accepted_at=now_ts,
            privacy_accepted_at=now_ts,
        )
        Profile.objects.create(user=user, name=name, language="Hinglish", minutes=60)
        StudentOnboarding.objects.create(user=user, current_step=1, completed_steps=[])

        if invite is not None:
            invite.used_by = user
            invite.used_at = now_ts
            invite.save(update_fields=["used_by", "used_at"])

        return user


def can_resend_verification(user: User) -> tuple[bool, int]:
    sec = AccountSecurity.objects.filter(user=user).first()
    if not sec:
        return False, 0
    if sec.email_verified:
        return False, 0
    cooldown = int(getattr(settings, "ORBIT_EMAIL_RESEND_COOLDOWN", 60))
    if not sec.last_verification_sent:
        return True, 0
    elapsed = (timezone.now() - sec.last_verification_sent).total_seconds()
    remaining = int(max(0, cooldown - elapsed))
    return remaining == 0, remaining


def email_verified_or_legacy(user: User) -> bool:
    """Legacy username-only accounts (no AccountSecurity row) remain unaffected."""
    if not getattr(settings, "ORBIT_REQUIRE_EMAIL_VERIFICATION", True):
        return True
    sec = AccountSecurity.objects.filter(user=user).first()
    if sec is None or not sec.normalized_email:
        return True
    return bool(sec.email_verified)
