"""Unified controlled AI Academic Tool Contract (read-only orchestration over existing engines).

Does NOT duplicate mastery, planner, revision, assessment, or retrieval logic.
Every private student tool is owner-scoped, read-only, and subject to assessment guards.
Never sends private student context to external providers.
"""

from typing import Any

from django.db.models import Count

from study import diagnostics, graph, mastery, planner, revision
from study.content import APPROVED
from study.models import (
    Concept,
    Dependency,
    Mistake,
    Question,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)

from .exam_analytics import analyse_exam_patterns as _analyse_patterns
from .gateway import validate_owner
from .providers import Failure, enabled
from .retrieval import retrieve_detailed
from .retrieval import search_formulas as _search_formulas


def _guard_assessment(user):
    if (
        user.attempt_set.filter(submitted=None).exists()
        or user.diagnostics.filter(ended=None).exists()
    ):
        raise Failure("assessment")


def search_academic_content(
    user, workspace: str, query: str, *, limit: int = 4, **filters
) -> dict[str, Any]:
    """Authorized RAG chunk search (respects Reviewed/Demo gates)."""
    validate_owner(user, workspace, "search")
    _guard_assessment(user)
    if not enabled():
        return {"status": "disabled", "workspace": workspace, "results": []}
    hits = retrieve_detailed(
        user, workspace, query, limit=limit, method="hybrid", **filters
    )
    return {
        "status": "ok" if hits else "insufficient",
        "workspace": workspace,
        "results": [
            {
                "document": item["document_code"],
                "version": item["document_version"],
                "source": item["source_code"],
                "review_status": item["review_status"],
                "title": item["chunk"].document.title,
                "concept": item["concept_id"],
                "headings": item["chunk"].headings,
                "excerpt": item["chunk"].text,
                "digest": item["chunk"].digest,
                "score": item["score"],
                "rank": item["rank"],
                "intent": item["intent"],
                "model_identity": item["model_identity"],
            }
            for item in hits
        ],
    }


def get_concept(
    concept_id: str, *, syllabus_version: str | None = None
) -> dict[str, Any] | None:
    """Return canonical concept identity + syllabus placement provenance."""
    c = Concept.objects.filter(pk=concept_id).first()
    if not c:
        return None
    ver = (
        SyllabusVersion.objects.filter(pk=syllabus_version).first()
        if syllabus_version
        else SyllabusVersion.objects.order_by("-year", "-created").first()
    )
    node = (
        SyllabusNode.objects.filter(version=ver, kind="Concept", concept=c)
        .select_related("parent", "parent__parent", "parent__parent__parent")
        .first()
        if ver
        else None
    )
    return {
        "concept_id": c.pk,
        "subject": c.subject,
        "name": c.name,
        "chapter": c.chapter,
        "origin_version": c.version,
        "syllabus_version": ver.pk if ver else None,
        "syllabus_state": ver.state if ver else None,
        "placement_code": node.code if node else None,
        "placement_review": node.review if node else None,
        "grade": node.grade if node else None,
        "strand": node.strand if node else None,
        "learning_objective": c.task,
    }


def search_formulas(
    user, workspace: str, query: str, *, limit: int = 5, **filters
) -> dict[str, Any]:
    """Formula-focused retrieval over authorized workspace documents."""
    validate_owner(user, workspace, "search")
    _guard_assessment(user)
    if not enabled():
        return {"status": "disabled", "workspace": workspace, "results": []}
    hits = _search_formulas(user, workspace, query, limit=limit, **filters)
    return {
        "status": "ok" if hits else "insufficient",
        "workspace": workspace,
        "results": [
            {
                "document": h.document.code,
                "concept": h.document.concept_id,
                "excerpt": h.text,
                "digest": h.digest,
            }
            for h in hits
        ],
    }


def search_pyqs(
    *, concept_id: str | None = None, subject: str | None = None
) -> dict[str, Any]:
    """Return ONLY authorized PYQ sources/questions (currently 0 — rights pending)."""
    qs = Question.objects.filter(
        APPROVED,
        reference__category="Official paper",
        reference__verified=True,
        state="Approved",
    )
    ver, mapping = mastery.catalog("Reviewed")
    if not ver or not diagnostics.policy()["ready"]:
        qs = qs.none()
    else:
        qs = qs.filter(syllabus=ver.pk, concept_id__in=mapping)
    if concept_id:
        qs = qs.filter(concept_id=concept_id)
    if subject:
        qs = qs.filter(concept__subject=subject)
    count = qs.count()
    return {
        "status": "ok" if count else "unavailable_rights_pending",
        "count": count,
        "items": list(
            qs.values("code", "family", "concept_id", "purpose", "difficulty")[:20]
        ),
        "note": "No answer keys exposed. Original practice items are never returned as PYQs.",
    }


def analyse_exam_patterns(
    exam_records: list[dict[str, Any]],
    key_records: list[dict[str, Any]],
    **kwargs,
) -> dict[str, Any]:
    """Delegate to deterministic historical analytics with synthetic provenance guard."""
    return _analyse_patterns(exam_records, key_records, **kwargs)


def get_prerequisites(
    concept_id: str, *, workspace: str = "Reviewed"
) -> dict[str, Any]:
    """Return prerequisite edges (strictly distinguishing Reviewed vs Candidate)."""
    live_version, live_mapping = mastery.catalog("Reviewed")
    ver = live_version or SyllabusVersion.objects.order_by("-year", "-created").first()
    if not ver:
        return {"status": "no_syllabus", "reviewed": [], "candidates": []}
    reviewed_deps = list(
        Dependency.objects.filter(
            version=ver,
            target_id=concept_id,
            review="Reviewed",
            source_id__in=live_mapping,
        ).values("source_id", "kind", "priority", "rationale")
        if live_version and concept_id in live_mapping
        else []
    )
    candidate_deps = []
    if workspace != "Reviewed":
        candidate_deps = list(
            Dependency.objects.filter(version=ver, target_id=concept_id)
            .exclude(review="Reviewed")
            .values("source_id", "kind", "priority", "review", "rationale")
        )
    nodes = set(live_mapping)
    ancestors = (
        sorted(graph.Graph.reviewed(ver, nodes).prerequisites(concept_id))
        if concept_id in nodes
        else []
    )
    return {
        "status": "ok",
        "syllabus_version": ver.pk,
        "concept_id": concept_id,
        "reviewed": reviewed_deps,
        "candidates": candidate_deps,
        "reviewed_ancestors": ancestors,
    }


def get_student_mastery(
    user, workspace: str, *, concept_id: str | None = None
) -> dict[str, Any]:
    """PRIVATE owner-scoped read-only delegation to study.mastery.states()."""
    validate_owner(user, workspace, "explain")
    _guard_assessment(user)
    data = mastery.states(user, workspace, code=concept_id)
    return {
        "status": "ok",
        "privacy": "PRIVATE",
        "workspace": workspace,
        "states": data,
    }


def get_student_mistakes(user, workspace: str, *, limit: int = 10) -> dict[str, Any]:
    """PRIVATE owner-scoped recent open mistakes (never reveals answer keys)."""
    validate_owner(user, workspace, "mistake")
    _guard_assessment(user)
    rows = list(
        Mistake.objects.filter(
            origin__user=user,
            origin__workspace=workspace,
            origin__submitted__isnull=False,
            origin__invalid=False,
        )
        .select_related("origin__question__concept")
        .order_by("-origin__submitted")[: max(1, min(20, limit))]
    )
    return {
        "status": "ok",
        "privacy": "PRIVATE",
        "workspace": workspace,
        "mistakes": [
            {
                "id": m.pk,
                "concept": m.origin.question.concept_id,
                "subject": m.origin.question.concept.subject,
                "status": m.status,
                "cause": getattr(m, "cause", ""),
            }
            for m in rows
        ],
    }


def select_questions(
    user, workspace: str, concept_id: str, *, purpose: str = "Practice"
) -> dict[str, Any]:
    """Count eligible non-leaking questions (blocks active assessments; NEVER returns answer keys)."""
    validate_owner(user, workspace, "explain")
    _guard_assessment(user)
    ver, _ = mastery.catalog(workspace)
    eligible = mastery.eligible(workspace, ver, [concept_id], user=user).filter(
        purpose=purpose
    )
    return {
        "status": "ok",
        "workspace": workspace,
        "concept_id": concept_id,
        "purpose": purpose,
        "eligible_count": eligible.count(),
        "eligible_families": eligible.values("family").distinct().count(),
        "note": "Answer keys and reserved assessment content are never exposed.",
    }


def get_revision_schedule(user, workspace: str) -> dict[str, Any]:
    """PRIVATE owner-scoped delegation to existing study.revision."""
    validate_owner(user, workspace, "revision")
    _guard_assessment(user)
    plan = revision.plan(user, workspace)
    queue = [
        {
            k: item.get(k)
            for k in (
                "code",
                "bucket",
                "action",
                "level",
                "required",
                "estimated_seconds",
                "blocks",
            )
        }
        for group in ("actionable", "upcoming", "blocked")
        for item in plan[group]
    ]
    return {
        "status": "ok",
        "privacy": "PRIVATE",
        "workspace": workspace,
        "due_count": len(plan["due"]),
        "items": queue[:10],
    }


def analyse_mock_test(user, workspace: str) -> dict[str, Any]:
    """PRIVATE owner-scoped summary of submitted mock/attempt history (no keys)."""
    validate_owner(user, workspace, "explain")
    _guard_assessment(user)
    qs = user.attempt_set.filter(
        workspace=workspace,
        submitted__isnull=False,
        invalid=False,
        question__purpose__in=("Mock", "Simulation", "Sectional"),
    )
    by_purpose = dict(
        qs.values("question__purpose")
        .annotate(n=Count("id"))
        .values_list("question__purpose", "n")
    )
    return {
        "status": "ok",
        "privacy": "PRIVATE",
        "workspace": workspace,
        "submitted_attempts": qs.count(),
        "by_purpose": by_purpose,
    }


def propose_study_plan(user, workspace: str) -> dict[str, Any]:
    """Proposal-only read of current StudyPlan (never mutates plans directly)."""
    validate_owner(user, workspace, "planning")
    _guard_assessment(user)
    latest = (
        StudyPlan.objects.filter(user=user, workspace=workspace)
        .order_by("-day", "-generation")
        .first()
    )
    return {
        "status": "ok" if latest else "no_plan",
        "privacy": "PRIVATE",
        "proposal_only": True,
        "latest_day": latest.day.isoformat() if latest else None,
        "generation": latest.generation if latest else None,
        "planner_engine": planner.__name__,
    }


TOOL_REGISTRY = {
    "search_academic_content": search_academic_content,
    "get_concept": get_concept,
    "search_formulas": search_formulas,
    "search_pyqs": search_pyqs,
    "analyse_exam_patterns": analyse_exam_patterns,
    "get_prerequisites": get_prerequisites,
    "get_student_mastery": get_student_mastery,
    "get_student_mistakes": get_student_mistakes,
    "select_questions": select_questions,
    "get_revision_schedule": get_revision_schedule,
    "analyse_mock_test": analyse_mock_test,
    "propose_study_plan": propose_study_plan,
}
