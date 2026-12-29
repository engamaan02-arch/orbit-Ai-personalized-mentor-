"""Single authoritative workspace resolver for all student-facing Orbit views.

Eliminates inconsistent Demo vs Preview vs Reviewed states across Overview, Learn,
Practice, AI Tutor, Diagnostics, Mock Tests, Planner, Revision, Analytics,
Baseline, Question Bank, and Historical Intelligence.

Invariants:
- Active unsubmitted attempt or running diagnostic locks the workspace cleanly.
- Unauthorized users NEVER receive 'Preview' (fail-closed).
- Authorized Preview users default to 'Preview' (never silently redirected to 'Demo').
- 'Demo', 'Preview' (provisional), and 'Reviewed' (approval-gated) stay strictly isolated.
"""

from __future__ import annotations

from .content import MODES
from .preview import can_use_preview


def _cached_can_preview(request, user) -> bool:
    if request is not None and hasattr(request, "_orbit_can_preview"):
        return bool(request._orbit_can_preview)
    val = can_use_preview(user)
    if request is not None:
        request._orbit_can_preview = val
    return val


def resolve_workspace(request, *, persist: bool = True) -> str:
    """Return the single authoritative workspace for this authenticated request."""
    if request is not None and hasattr(request, "_orbit_workspace"):
        return str(request._orbit_workspace)
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        return "Demo"

    # 1. Active running diagnostic or unsubmitted non-parked attempt takes strict precedence.
    allow_preview = _cached_can_preview(request, user)
    if hasattr(user, "diagnostics"):
        running_diag = user.diagnostics.filter(ended=None, state="Running").only("workspace").first()
        request._orbit_running_diag = bool(running_diag)
        if running_diag and running_diag.workspace in MODES:
            mode = running_diag.workspace
            if mode == "Preview" and not allow_preview:
                mode = "Demo"
            if persist and hasattr(request, "session") and request.session.get("workspace") != mode:
                request.session["workspace"] = mode
            request._orbit_workspace = mode
            return mode

    if hasattr(user, "attempt_set"):
        active_att = (
            user.attempt_set.filter(submitted=None, parked=False)
            .only("workspace")
            .first()
        )
        if active_att and active_att.workspace in MODES:
            mode = active_att.workspace
            if mode == "Preview" and not allow_preview:
                mode = "Demo"
            if persist and hasattr(request, "session") and request.session.get("workspace") != mode:
                request.session["workspace"] = mode
            request._orbit_workspace = mode
            return mode

    # 2. Explicit valid session choice (authorized).
    raw = request.session.get("workspace") if hasattr(request, "session") else None
    if raw in MODES:
        mode = "Demo" if (raw == "Preview" and not allow_preview) else raw
    else:
        # 3. Default workspace: authorized private pilot users land in coherent Preview;
        #    everyone else starts in Demo until Reviewed inventory is approved.
        #    Do not dirty django_session on read-only GET defaults.
        mode = "Preview" if allow_preview else "Demo"
        request._orbit_workspace = mode
        return mode

    if persist and hasattr(request, "session") and request.session.get("workspace") != mode:
        request.session["workspace"] = mode
    request._orbit_workspace = mode
    return mode


def workspace_context(request) -> dict:
    """Context processor exposing unified resolved_workspace, allowed_modes & can_preview."""
    user = getattr(request, "user", None)
    if not user or not getattr(user, "is_authenticated", False):
        return {
            "can_preview": False,
            "resolved_workspace": "Demo",
            "allowed_modes": ("Demo", "Reviewed", "Independent"),
        }
    allow_preview = _cached_can_preview(request, user)
    raw = request.session.get("workspace") if hasattr(request, "session") else None
    if hasattr(request, "_orbit_workspace"):
        ws = request._orbit_workspace
    elif raw in MODES and not (raw == "Preview" and not allow_preview):
        ws = raw
    else:
        ws = "Preview" if allow_preview else "Demo"
    return {
        "can_preview": allow_preview,
        "resolved_workspace": ws,
        "allowed_modes": ("Demo", "Preview", "Reviewed", "Independent")
        if allow_preview
        else ("Demo", "Reviewed", "Independent"),
    }
