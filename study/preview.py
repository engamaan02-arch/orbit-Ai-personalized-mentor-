"""Explicit authorization, eligibility and read helpers for the isolated Private Preview workspace.

Security & academic invariants:
- Default DISABLED for every user (including staff) unless AccountSecurity.preview_enabled=True.
- Grants ZERO staff/reviewer/approval privileges.
- Keeps Demo, Private Preview (unverified provisional), and Reviewed (approval-gated) strictly isolated.
- Never modifies or approves Pending questions.
- Keeps quarantined, stub, and malformed items inspectable only (never scored practice).
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from django.db.models import Q
from django.utils import timezone

from .models import AccountSecurity, Question, SyllabusNode, SyllabusVersion

PREVIEW_MODE = "Preview"
BASE_MODES = ("Demo", "Reviewed", "Independent")

# Sources treated as unverified owner-supplied/original pending content for Preview inspection/practice.
# Raw copyrighted PDFs are never exposed here.
EXCLUDED_PRACTICE_PREFIXES = ("p5e-gap-",)


def can_use_preview(user) -> bool:
    """Fail-closed check: only explicitly enabled active accounts may access Private Preview."""
    if not user or not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    return AccountSecurity.objects.filter(user_id=user.pk, preview_enabled=True).exists()


def available_modes(user) -> tuple[str, ...]:
    """Return workspace choices visible to this specific account."""
    if can_use_preview(user):
        return ("Demo", "Preview", "Reviewed", "Independent")
    return BASE_MODES


def set_preview_access(target_user, *, enabled: bool, actor=None) -> AccountSecurity:
    """Admin-only helper to explicitly enable or revoke Private Preview for one account."""
    sec, _ = AccountSecurity.objects.get_or_create(user=target_user)
    sec.preview_enabled = bool(enabled)
    if enabled:
        sec.preview_granted_at = timezone.now()
        sec.preview_granted_by = actor if actor and actor.is_authenticated else None
    else:
        sec.preview_granted_at = None
        sec.preview_granted_by = None
    sec.save(
        update_fields=[
            "preview_enabled",
            "preview_granted_at",
            "preview_granted_by",
            "updated",
        ]
    )
    return sec


def preview_substantive_q() -> Q:
    """All substantive non-stub Pending original questions (never Demo, never coverage stubs)."""
    return (
        Q(state="Pending", demo=False)
        & ~Q(code__startswith="p5e-gap-")
        & ~Q(authoring="Demo")
    )


def is_preview_practice_eligible(q: Question) -> bool:
    """Strict runtime check for unverified Private Preview practice eligibility."""
    if q.state != "Pending" or q.demo or q.authoring == "Demo":
        return False
    if any(q.code.startswith(p) for p in EXCLUDED_PRACTICE_PREFIXES):
        return False
    if not (q.stem or "").strip() or len(q.stem.strip()) < 8:
        return False
    if not isinstance(q.options, list) or len(q.options) != 4:
        return False
    if any(not str(opt).strip() for opt in q.options):
        return False
    if q.key not in (0, 1, 2, 3):
        return False
    return True


def preview_practice_queryset(user=None, *, purposes=None):
    """Eligible substantive Pending questions for isolated unverified Private Preview practice."""
    qs = Question.objects.filter(preview_substantive_q()).exclude(
        reference_id__in=("quarantined",)
    )
    if purposes is not None:
        qs = qs.filter(purpose__in=purposes)
    if user is not None:
        qs = qs.exclude(
            family__in=user.attempt_set.filter(workspace=PREVIEW_MODE).values("family")
        )
    return qs


def preview_concept_scope(version: SyllabusVersion | None) -> dict[str, dict[str, str]]:
    """ALL canonical active PCB concepts under the active syllabus (Provisional/Draft allowed in Preview)."""
    if not version:
        return {}
    nodes = list(
        SyllabusNode.objects.filter(
            version=version, active=True, subject__in=("Physics", "Chemistry", "Biology")
        ).select_related("parent")
    )
    by_id = {n.pk: n for n in nodes}
    result: dict[str, dict[str, str]] = {}
    for n in nodes:
        if not n.concept_id:
            continue
        path = []
        cur = n
        seen = set()
        while cur and cur.pk not in seen:
            seen.add(cur.pk)
            path.append(cur)
            cur = by_id.get(cur.parent_id) if cur.parent_id else None
        path.reverse()
        chapter_name = next((p.name for p in path if p.kind == "Chapter"), n.subject)
        result[n.concept_id] = {
            "name": n.name,
            "subject": n.subject,
            "chapter": chapter_name,
            "placement": n.code,
            "source": n.citation or version.title,
        }
    return result


def has_active_assessment_on(user, q: Question) -> bool:
    """Prevent answer/solution leakage if this user has an unsubmitted active check on this question/family."""
    if not user or not user.is_authenticated:
        return False
    return user.attempt_set.filter(submitted=None).filter(
        Q(question_id=q.pk) | Q(family=q.family)
    ).exists()


@lru_cache(maxsize=4)
def _load_pack_cached(filename: str, mtime: float) -> tuple[dict[str, Any], ...]:
    from intelligence.data_paths import resolve_data_file

    path = resolve_data_file(filename, f".audit/content-staging/json-packs/{filename}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return tuple(raw.get("records", []))
    except (OSError, ValueError):
        return ()


def _pack(filename: str) -> list[dict[str, Any]]:
    from intelligence.data_paths import resolve_data_file

    path = resolve_data_file(filename, f".audit/content-staging/json-packs/{filename}")
    if not path.is_file():
        return []
    return list(_load_pack_cached(filename, path.stat().st_mtime))


def concept_learning_bundle(concept_id: str) -> dict[str, Any]:
    """Read real persisted draft documents, chunks, staged formulas & misconceptions for Preview Learn."""
    from intelligence.models import Document

    docs = list(
        Document.objects.filter(concept_id=concept_id, current=True)
        .prefetch_related("chunks")
        .order_by("code")[:8]
    )
    doc_items = []
    for d in docs:
        chunks = list(d.chunks.all().order_by("position")[:6])
        doc_items.append(
            {
                "title": d.title,
                "code": d.code,
                "state": d.state,
                "source_id": d.source_id,
                "chunks": [{"position": c.position, "headings": c.headings, "text": c.text} for c in chunks],
            }
        )

    formulas = [
        r
        for r in (
            _pack("formulas-phase5e3-rich.json")
            or _pack("formulas-phase5e3.json")
            or _pack("formulas-phase5d3.json")
        )
        if r.get("concept_id") == concept_id
    ][:12]

    misconceptions = [
        {
            "id": r.get("id"),
            "statement": r.get("statement") or r.get("title") or r.get("misconception") or "",
            "correction": r.get("correction") or r.get("explanation") or "",
        }
        for r in (
            _pack("misconceptions-phase5e3-rich.json")
            or _pack("misconceptions-phase5e3.json")
            or _pack("misconceptions-phase5d3.json")
        )
        if r.get("concept_id") == concept_id
    ][:10]

    pending_q_count = Question.objects.filter(
        preview_substantive_q(), concept_id=concept_id
    ).count()
    guided_q = list(
        Question.objects.filter(
            preview_substantive_q(), concept_id=concept_id, purpose="Guided"
        ).order_by("difficulty", "pk")[:4]
    )
    practice_q = list(
        Question.objects.filter(
            preview_substantive_q(), concept_id=concept_id
        )
        .exclude(purpose="Guided")
        .order_by("difficulty", "pk")[:6]
    )
    return {
        "documents": doc_items,
        "formulas": formulas,
        "misconceptions": misconceptions,
        "pending_q_count": pending_q_count,
        "guided_q": guided_q,
        "practice_q": practice_q,
    }


def difficulty_band(raw: str | None) -> str:
    return {
        "Easy": "L1",
        "Medium": "L2",
        "Hard": "L3",
        "Challenging": "L3",
        "Multi-concept": "L4",
    }.get(raw or "", "L2")


def preview_context(request):
    """Lightweight template context processor exposing only boolean can_preview."""
    user = getattr(request, "user", None)
    return {"can_preview": can_use_preview(user)}
