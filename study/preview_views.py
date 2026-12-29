"""Authorized Private Preview workspace views: hub, paginated 11k+ Question Browser,
safe question inspector, isolated unverified practice launcher, and admin access toggle.

All views fail closed (403) unless AccountSecurity.preview_enabled=True for the signed-in user.
Never approves questions, never exposes active-assessment answers, never serves raw PDFs.
"""

from __future__ import annotations

from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import preview as pv
from .locking import lock_student
from .models import AccountSecurity, Concept, Question, SyllabusNode, SyllabusVersion
from .views import issue_check


def _require_preview(request):
    if not pv.can_use_preview(request.user):
        raise PermissionDenied("Private Preview access is not enabled for this account.")


def _active_version() -> SyllabusVersion | None:
    return (
        SyllabusVersion.objects.filter(state__in=["Official", "Provisional", "Draft"])
        .order_by("-year", "-created")
        .first()
    )


def preview_home(request):
    _require_preview(request)
    version = _active_version()
    base_qs = Question.objects.filter(pv.preview_substantive_q())
    by_subj = dict(
        base_qs.values_list("concept__subject").annotate(n=Count("id"))
    )
    by_purpose = dict(base_qs.values_list("purpose").annotate(n=Count("id")))
    by_diff = dict(base_qs.values_list("difficulty").annotate(n=Count("id")))
    distinct_families = base_qs.values("family").distinct().count()
    stubs_count = Question.objects.filter(code__startswith="p5e-gap-").count()
    demo_count = Question.objects.filter(demo=True).count()
    approved_count = Question.objects.filter(state="Approved").count()

    chap_count = (
        SyllabusNode.objects.filter(version=version, kind="Chapter", active=True).count()
        if version
        else 0
    )
    topic_count = (
        SyllabusNode.objects.filter(version=version, kind="Topic", active=True).count()
        if version
        else 0
    )
    concept_count = (
        SyllabusNode.objects.filter(
            version=version, kind="Concept", active=True, concept__isnull=False
        ).count()
        if version
        else 0
    )
    from intelligence.models import Chunk, Document, Embedding

    return render(
        request,
        "preview/home.html",
        {
            "page": "Private Preview",
            "version": version,
            "workspace": request.session.get("workspace", "Demo"),
            "total_substantive": base_qs.count(),
            "distinct_families": distinct_families,
            "by_subject": by_subj,
            "by_purpose": by_purpose,
            "by_diff": by_diff,
            "stubs_count": stubs_count,
            "demo_count": demo_count,
            "approved_count": approved_count,
            "chap_count": chap_count,
            "topic_count": topic_count,
            "concept_count": concept_count,
            "doc_count": Document.objects.filter(current=True).count(),
            "chunk_count": Chunk.objects.filter(document__current=True).count(),
            "emb_count": Embedding.objects.count(),
            "attempts_preview": request.user.attempt_set.filter(workspace="Preview").count(),
            "attempts_demo": request.user.attempt_set.filter(workspace="Demo").count(),
        },
    )


def preview_questions(request):
    """Fast paginated browser across ALL 11,378+ Pending questions (never dumps all rows at once)."""
    _require_preview(request)
    f = request.GET
    state_filter = (f.get("state") or "Pending").strip()
    origin_filter = (f.get("origin") or "original").strip()
    subject = (f.get("subject") or "").strip()
    chapter = (f.get("chapter") or "").strip()
    concept = (f.get("concept") or "").strip()
    difficulty = (f.get("difficulty") or "").strip()
    purpose = (f.get("purpose") or "").strip()
    kind = (f.get("kind") or "").strip()
    source = (f.get("source") or "").strip()
    query = (f.get("q") or "").strip()

    qs = Question.objects.select_related("concept", "reference").order_by("concept__subject", "code", "-version")

    if state_filter == "Pending":
        qs = qs.filter(state="Pending", demo=False).exclude(code__startswith="p5e-gap-")
    elif state_filter == "Stub":
        qs = qs.filter(code__startswith="p5e-gap-")
    elif state_filter == "Demo":
        qs = qs.filter(demo=True)
    elif state_filter == "Approved":
        qs = qs.filter(state="Approved")
    elif state_filter == "All":
        pass

    if origin_filter == "original":
        qs = qs.exclude(reference__code__icontains="pyq")
    elif origin_filter == "historical":
        qs = qs.filter(reference__code__icontains="pyq")

    if subject in ("Physics", "Chemistry", "Biology"):
        qs = qs.filter(concept__subject=subject)
    if chapter:
        qs = qs.filter(concept__chapter=chapter)
    if concept:
        qs = qs.filter(concept_id=concept)
    if difficulty:
        qs = qs.filter(difficulty=difficulty)
    if purpose:
        qs = qs.filter(purpose=purpose)
    if kind:
        qs = qs.filter(kind=kind)
    if source:
        qs = qs.filter(reference_id=source)
    if query:
        qs = qs.filter(
            Q(code__icontains=query)
            | Q(stem__icontains=query)
            | Q(family__icontains=query)
            | Q(skill__icontains=query)
            | Q(concept__name__icontains=query)
        )

    total_match = qs.count()
    page_obj = Paginator(qs, 25).get_page(f.get("page"))

    # Annotate lightweight eligibility badge for rendered 25 items only
    rows = [
        {
            "q": item,
            "eligible": pv.is_preview_practice_eligible(item),
            "band": pv.difficulty_band(item.difficulty),
        }
        for item in page_obj.object_list
    ]

    chapters = sorted(
        Concept.objects.exclude(version="demo-v1")
        .filter(**({"subject": subject} if subject in ("Physics", "Chemistry", "Biology") else {}))
        .values_list("chapter", flat=True)
        .distinct()
    )
    sources = list(
        Question.objects.filter(state="Pending", demo=False)
        .exclude(reference_id__isnull=True)
        .values_list("reference_id", flat=True)
        .distinct()
        .order_by("reference_id")
    )
    purposes = ["Diagnostic", "Practice", "Retest", "Retention", "Guided", "Mock", "Sectional"]
    difficulties = ["Easy", "Medium", "Hard", "Unknown"]

    params = f.copy()
    params.pop("page", None)

    return render(
        request,
        "preview/questions.html",
        {
            "page": "Question Bank",
            "rows": rows,
            "page_obj": page_obj,
            "total_match": total_match,
            "filters": {
                "state": state_filter,
                "origin": origin_filter,
                "subject": subject,
                "chapter": chapter,
                "concept": concept,
                "difficulty": difficulty,
                "purpose": purpose,
                "kind": kind,
                "source": source,
                "q": query,
            },
            "chapters": chapters,
            "sources": sources,
            "purposes": purposes,
            "difficulties": difficulties,
            "params": params.urlencode(),
            "active_check": request.user.attempt_set.filter(submitted=None, parked=False).first(),
        },
    )


def preview_question_detail(request, pk: int):
    _require_preview(request)
    q = get_object_or_404(Question.objects.select_related("concept", "reference"), pk=pk)
    locked_solution = pv.has_active_assessment_on(request.user, q)
    eligible = pv.is_preview_practice_eligible(q)
    return render(
        request,
        "preview/question_detail.html",
        {
            "page": f"Question {q.code}",
            "q": q,
            "band": pv.difficulty_band(q.difficulty),
            "eligible": eligible,
            "locked_solution": locked_solution,
            "correct_text": q.options[q.key] if (not locked_solution and isinstance(q.options, list) and 0 <= q.key < len(q.options)) else None,
        },
    )


@require_POST
@transaction.atomic
def preview_question_practice(request, pk: int):
    """Launch a single eligible Pending question in isolated unverified Preview practice."""
    _require_preview(request)
    lock_student(request.user)
    if request.user.diagnostics.filter(ended=None, state="Running").exists():
        return redirect("diagnostics")
    active = request.user.attempt_set.filter(submitted=None, parked=False).first()
    if active:
        return redirect("quiz", active.pk)
    q = get_object_or_404(Question, pk=pk)
    if not pv.is_preview_practice_eligible(q):
        return HttpResponse(
            "This item is inspection-only (stub, demo, quarantined, or incomplete) and cannot enter scored practice.",
            status=400,
        )
    request.session["workspace"] = pv.PREVIEW_MODE
    return issue_check(request.user, pv.PREVIEW_MODE, q, None, preview_unverified=True)


def preview_access_admin(request):
    """Simple staff-only workflow to grant/revoke Private Preview without granting staff privileges."""
    if not request.user.is_active or not request.user.is_staff:
        raise PermissionDenied
    if request.method == "POST":
        uid = request.POST.get("user_id")
        action = request.POST.get("action")
        if uid and uid.isdigit() and action in ("grant", "revoke"):
            target = get_object_or_404(User, pk=int(uid))
            pv.set_preview_access(target, enabled=(action == "grant"), actor=request.user)
        return redirect("preview_access_admin")

    users = list(User.objects.select_related("security", "profile").order_by("id"))
    rows = []
    for u in users:
        sec = AccountSecurity.objects.filter(user=u).first()
        rows.append(
            {
                "user": u,
                "name": getattr(getattr(u, "profile", None), "name", "") or u.username,
                "enabled": bool(sec and sec.preview_enabled),
                "granted_at": sec.preview_granted_at if sec else None,
            }
        )
    return render(
        request,
        "preview/access.html",
        {"page": "Private Preview Access", "rows": rows},
    )
