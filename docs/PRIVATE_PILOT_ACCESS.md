# Private Invite-Only Pilot Access Guide

## Default Security Posture
- `ORBIT_REGISTRATION_MODE=invite_only` (public open signup disabled).
- `ORBIT_REQUIRE_EMAIL_VERIFICATION=1` (students cannot enter onboarding until email token is confirmed).
- New student accounts receive **`is_staff=False`**, **`is_superuser=False`**, and **`preview_enabled=False`** (fail-closed).
- Only an active staff owner can issue invites (`/invites/`) and toggle isolated `Preview` access (`/preview/access/`).

## Onboarding Areeba (Online URL After Launch)
1. Owner signs in as staff → opens `/invites/` → creates a single-use invite restricted to Areeba's email (`valid_days=14`).
2. Share the private URL + single-use invite code securely (never commit/log codes).
3. Areeba creates her own account, confirms her email link, and signs in.
4. Owner opens `/preview/access/` and enables isolated **Preview** workspace for her account (grants access to provisional `265` concepts & `11,438` Pending questions — keeps `0` Approved honest and blocks public/unauth access).
5. Areeba completes all 9 onboarding steps herself (profile, previous attempts, chapter confidence, adaptive diagnostic, baseline report, target, capacity, roadmap activation, dashboard). **Never fill her academic answers or ratings on her behalf.**

## Revoking Access
- Disable/revoke unused invites at `/invites/`.
- Revoke Preview access instantly at `/preview/access/` (takes effect on the next request).
- Deactivate any account via Django Admin (`is_active=False`).
