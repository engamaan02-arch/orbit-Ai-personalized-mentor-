"""Public entry, email registration, verification, password recovery, and invite views."""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, update_session_auth_hash
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.urls import reverse

from . import auth_service
from .models import AccountSecurity, RegistrationInvite


def _client_ip(request) -> str:
    return request.META.get("REMOTE_ADDR", "local")


def _abs_url(request, name: str, token: str) -> str:
    return request.build_absolute_uri(reverse(name, kwargs={"token": token}))


@login_not_required
def welcome(request):
    """Premium unauthenticated entry experience (no fabricated stats/testimonials)."""
    if request.user.is_authenticated:
        return redirect("/")
    return render(
        request,
        "auth/welcome.html",
        {
            "title": "Welcome",
            "registration_mode": auth_service.registration_mode(),
        },
    )


@login_not_required
def privacy(request):
    return render(
        request, "auth/legal.html", {"title": "Privacy Policy", "kind": "privacy"}
    )


@login_not_required
def terms(request):
    return render(
        request, "auth/legal.html", {"title": "Terms of Service", "kind": "terms"}
    )


@login_not_required
def login_view(request):
    """Supports BOTH email and legacy username login + Remember me + rate limiting."""
    if request.user.is_authenticated:
        return redirect("/")
    error = ""
    identifier = ""
    if request.method == "POST":
        identifier = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        remember = request.POST.get("remember_me") == "1"
        if not auth_service.rate_allow(
            "login",
            f"{_client_ip(request)}:{identifier.lower()}",
            limit=12,
            window_s=300,
        ):
            error = (
                "Too many sign-in attempts. Please wait a few minutes and try again."
            )
        else:
            matched = auth_service.find_user_by_identifier(identifier)
            user = (
                authenticate(request, username=matched.username, password=password)
                if matched
                else None
            )
            if user is None or not user.is_active:
                error = "Invalid email/username or password."
            else:
                login(request, user)
                request.session.set_expiry(1209600 if remember else 0)
                if not auth_service.email_verified_or_legacy(user):
                    return redirect("verify_email_notice")
                explicit_next = request.POST.get("next") or request.GET.get("next")
                if explicit_next and explicit_next.startswith("/") and not explicit_next.startswith("//"):
                    return redirect(explicit_next)
                from .models import StudentOnboarding

                ob = StudentOnboarding.objects.filter(user=user).first()
                if (
                    ob is not None
                    and not ob.dismissed_for_legacy
                    and 9 not in (ob.completed_steps or [])
                ):
                    return redirect("onboarding_home")
                return redirect("/")
    return render(
        request,
        "auth/login.html",
        {
            "title": "Welcome back",
            "error": error,
            "identifier": identifier,
            "registration_mode": auth_service.registration_mode(),
        },
    )


@login_not_required
def register_view(request):
    """Invite-only (default) or open email-based student registration."""
    if request.user.is_authenticated:
        return redirect("/")
    mode = auth_service.registration_mode()
    error = ""
    form_data = {
        "full_name": "",
        "email": "",
        "invite_code": request.GET.get("invite", ""),
    }
    if request.method == "POST":
        form_data = {
            "full_name": (request.POST.get("full_name") or "").strip(),
            "email": (request.POST.get("email") or "").strip(),
            "invite_code": (request.POST.get("invite_code") or "").strip(),
        }
        if not auth_service.rate_allow(
            "register", _client_ip(request), limit=8, window_s=600
        ):
            error = "Too many registration attempts. Please try again later."
        else:
            try:
                user = auth_service.register_student(
                    full_name=form_data["full_name"],
                    email=form_data["email"],
                    password=request.POST.get("password") or "",
                    password_confirm=request.POST.get("password_confirm") or "",
                    accept_policies=request.POST.get("accept_policies") == "1",
                    invite_code=form_data["invite_code"],
                )
                auth_service.send_verification_email(
                    user,
                    user.email,
                    lambda tok: _abs_url(request, "verify_email_token", tok),
                )
                login(request, user)
                request.session.set_expiry(
                    1209600 if request.POST.get("remember_me") == "1" else 0
                )
                messages.success(
                    request,
                    "Account created. Please confirm your email address to continue onboarding.",
                )
                return redirect("verify_email_notice")
            except ValidationError as exc:
                error = " ".join(exc.messages)
    return render(
        request,
        "auth/register.html",
        {
            "title": "Create account",
            "mode": mode,
            "error": error,
            "form_data": form_data,
        },
    )


def verify_email_notice(request):
    """Shows verification status and cooldown-gated resend action (no tokens exposed!)."""
    sec = AccountSecurity.objects.filter(user=request.user).first()
    if sec is None or sec.email_verified:
        return redirect("onboarding_home")
    can_resend, wait_s = auth_service.can_resend_verification(request.user)
    return render(
        request,
        "auth/verify_email.html",
        {
            "title": "Verify your email",
            "email": sec.normalized_email or request.user.email,
            "can_resend": can_resend,
            "wait_s": wait_s,
            "local_backend": auth_service.is_local_email_backend(),
            "cooldown": getattr(settings, "ORBIT_EMAIL_RESEND_COOLDOWN", 60),
        },
    )


def verify_email_resend(request):
    if request.method != "POST":
        return redirect("verify_email_notice")
    sec = AccountSecurity.objects.filter(user=request.user).first()
    if sec is None or sec.email_verified:
        return redirect("onboarding_home")
    can_resend, wait_s = auth_service.can_resend_verification(request.user)
    if not can_resend:
        messages.warning(
            request, f"Please wait {wait_s}s before requesting another link."
        )
        return redirect("verify_email_notice")
    if not auth_service.rate_allow(
        "verify_resend", str(request.user.pk), limit=5, window_s=3600
    ):
        messages.warning(request, "Verification resend limit reached. Try again later.")
        return redirect("verify_email_notice")
    auth_service.send_verification_email(
        request.user,
        sec.normalized_email or request.user.email,
        lambda tok: _abs_url(request, "verify_email_token", tok),
    )
    messages.success(
        request,
        "A fresh verification email has been queued via the configured mail backend.",
    )
    return redirect("verify_email_notice")


@login_not_required
def verify_email_token(request, token):
    try:
        user = auth_service.consume_email_token(token, "verify")
    except ValidationError as exc:
        return render(
            request,
            "auth/verify_result.html",
            {
                "title": "Verification link invalid",
                "ok": False,
                "error": exc.messages[0],
            },
            status=400,
        )
    if request.user.is_authenticated and request.user.pk == user.pk:
        messages.success(request, "Email verified! Let's set up your study profile.")
        return redirect("onboarding_home")
    return render(
        request,
        "auth/verify_result.html",
        {"title": "Email verified", "ok": True, "error": ""},
    )


@login_not_required
def forgot_password(request):
    """Generic safe response — never reveals whether an email exists."""
    sent = False
    error = ""
    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        if not auth_service.rate_allow(
            "forgot_pw", _client_ip(request), limit=6, window_s=600
        ):
            error = "Too many reset requests. Please try again in a few minutes."
        else:
            if email:
                auth_service.send_password_reset_email(
                    email, lambda tok: _abs_url(request, "reset_password_token", tok)
                )
            sent = True
    dummy_mail = "dummy" in str(getattr(settings, "EMAIL_BACKEND", ""))
    return render(
        request,
        "auth/forgot_password.html",
        {
            "title": "Reset password",
            "sent": sent,
            "error": error,
            "local_backend": auth_service.is_local_email_backend(),
            "email_deferred": dummy_mail,
        },
    )


@login_not_required
def reset_password_token(request, token):
    error = ""
    done = False
    if request.method == "POST":
        pw1 = request.POST.get("password") or ""
        pw2 = request.POST.get("password_confirm") or ""
        if pw1 != pw2:
            error = "Passwords do not match."
        else:
            try:
                validate_password(pw1)
                user = auth_service.consume_email_token(token, "reset")
                user.set_password(pw1)
                user.save(update_fields=["password"])
                done = True
            except ValidationError as exc:
                error = " ".join(exc.messages)
    return render(
        request,
        "auth/reset_password.html",
        {"title": "Choose a new password", "error": error, "done": done},
    )


def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Your password has been updated.")
        return redirect("/settings/")
    return render(
        request,
        "auth/change_password.html",
        {"title": "Change password", "form": form},
    )


def invites_view(request):
    """Staff-only private registration invite generator & manager."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Staff access required.")
    created_code = ""
    error = ""
    if request.method == "POST":
        action = request.POST.get("action", "create")
        if action == "revoke":
            inv_id = request.POST.get("invite_id")
            RegistrationInvite.objects.filter(pk=inv_id, used_at__isnull=True).update(
                revoked=True
            )
            messages.success(request, "Invite revoked.")
            return redirect("invites")
        try:
            _inv, created_code = auth_service.create_invite(
                created_by=request.user,
                label=request.POST.get("label", ""),
                allowed_email=request.POST.get("allowed_email", ""),
                valid_days=int(request.POST.get("valid_days") or 14),
            )
        except (ValidationError, ValueError) as exc:
            error = str(exc)
    invites = RegistrationInvite.objects.order_by("-created")[:30]
    return render(
        request,
        "auth/invites.html",
        {
            "title": "Registration Invites",
            "invites": invites,
            "created_code": created_code,
            "error": error,
            "reg_mode": auth_service.registration_mode(),
        },
    )
