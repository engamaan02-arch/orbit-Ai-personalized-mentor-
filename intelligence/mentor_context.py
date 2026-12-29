"""Read-only minimized student context builder for the AI Mentor.

Strictly separates internal private context, approved academic metadata,
and provider-eligible context. Real student data stays DataClass.PRIVATE.
"""

import hashlib
import json

from django.utils import timezone

from study import diagnostics as dx
from study import mastery, revision
from study.diagnostic_report import current as diagnostic_current
from study.graph import Graph
from study.models import (
    Attempt,
    CoachingActivity,
    Concept,
    Mistake,
    StudyPlan,
)

from .mentor_memory import get_preferences, memory_snapshot
from .mentor_modes import get_mode
from .providers import DataClass, Failure


def _bucket_count(n: int) -> str:
    if n <= 0:
        return "0"
    if n == 1:
        return "1"
    return "2+"


def _bucket_interval(days) -> str:
    if not days:
        return "none"
    if days <= 3:
        return "short"
    if days <= 14:
        return "medium"
    return "long"


def _bucket_overdue(days: int) -> str:
    if not days or days <= 0:
        return "none"
    if days <= 7:
        return "due"
    return "gt7d"


def _fingerprint(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_context(
    user,
    workspace: str,
    *,
    concept_code: str | None = None,
    mode_key: str = "learn_basics",
    session=None,
    at=None,
    include_memory: bool = True,
) -> dict:
    """Assemble only the context relevant to this teaching request (read-only)."""
    if (
        not user
        or not user.is_active
        or not user.pk
        or workspace not in ("Demo", "Reviewed")
    ):
        raise Failure("denied")
    spec = get_mode(mode_key)
    if not spec:
        raise Failure("invalid")
    at = at or timezone.now()
    today = timezone.localdate(at)
    pref = get_preferences(user)
    version, mapping = mastery.catalog(workspace)
    concept = None
    if concept_code:
        concept = Concept.objects.filter(pk=concept_code).first()
    elif session and session.concept_id:
        concept = session.concept

    # Read mastery and revision ONLY for the targeted concept (no full history scan).
    mastery_info = {
        "state": "Unassessed",
        "sufficient": False,
        "retention": "Unassessed",
        "retained": False,
        "reopened": False,
        "conflict": False,
        "ready": False,
        "overdue": 0,
        "misses": 0,
        "interval": None,
        "corrective": "None",
        "mapped": False,
        "trust": "verified_evidence" if workspace == "Reviewed" else "demo_unverified",
    }
    revision_info = {
        "required": None,
        "bucket": None,
        "blocks": [],
        "due": None,
        "available": False,
    }
    diagnostic_finding = None
    prereqs = []
    prereq_gaps = []
    mistake_info = {
        "count": 0,
        "latest_cause": None,
        "latest_status": None,
        "has_open": False,
        "note_present": False,
        "trust": "student_confirmed_or_recorded",
    }
    latest_mistake_local = None

    if concept:
        code = concept.pk
        state_map = mastery.states(
            user, workspace, at=at, code=code, version=version, mapping=mapping
        )
        s = state_map.get(code)
        if s:
            mastery_info.update(
                {
                    k: s[k]
                    for k in (
                        "state",
                        "sufficient",
                        "retention",
                        "retained",
                        "reopened",
                        "conflict",
                        "ready",
                        "overdue",
                        "misses",
                        "interval",
                        "corrective",
                        "mapped",
                    )
                    if k in s
                }
            )
        if mode_key in ("quick_revision", "mistake", "learn_basics", "why_wrong"):
            rev = revision.plan(user, workspace, at=at, code=code)
            r_state = rev["states"].get(code)
            if r_state:
                revision_info = {
                    "required": r_state.get("required"),
                    "bucket": r_state.get("bucket"),
                    "blocks": list(r_state.get("blocks") or []),
                    "due": r_state["due"].isoformat() if r_state.get("due") else None,
                    "available": bool(r_state.get("available")),
                }
        # Released diagnostic findings only (never open or paused sessions).
        if not user.diagnostics.filter(ended=None).exists():
            diag = diagnostic_current(user, workspace, version)
            finding = diag.get("findings", {}).get(code)
            if finding:
                diagnostic_finding = {
                    "state": finding.get("state"),
                    "sufficient": bool(finding.get("sufficient")),
                    "trust": "released_diagnostic",
                }
        # Reviewed Required direct prerequisites only.
        if version and workspace == "Reviewed" and code in mapping:
            graph = Graph.reviewed(version, mapping)
            direct = graph.direct(code)
            if direct:
                dep_states = mastery.states(
                    user,
                    workspace,
                    at=at,
                    version=version,
                    items={
                        k: c
                        for c in Concept.objects.filter(pk__in=direct)
                        for k in (c.pk,)
                    },
                    mapping=mapping,
                )
                for dep in direct:
                    ds = dep_states.get(dep) or {}
                    item = {
                        "code": dep,
                        "name": ds.get("name", dep),
                        "state": ds.get("state", "Unassessed"),
                        "sufficient": bool(ds.get("sufficient")),
                        "reopened": bool(ds.get("reopened")),
                    }
                    prereqs.append(item)
                    if not item["sufficient"] or item["reopened"]:
                        prereq_gaps.append(item)
        # Recent mistakes for this concept (exclude active/paused diagnostic items).
        mistakes_qs = (
            Mistake.objects.filter(
                origin__user=user,
                origin__workspace=workspace,
                origin__invalid=False,
                origin__question__concept_id=code,
            )
            .exclude(
                origin__diagnostic_item__isnull=False,
                origin__diagnostic_item__session__ended=None,
            )
            .exclude(status="Withdrawn")
            .select_related("origin")
            .order_by("-pk")
        )
        m_list = list(mistakes_qs[:5])
        if m_list:
            top = m_list[0]
            mistake_info = {
                "count": len(m_list),
                "latest_cause": top.cause,
                "latest_status": top.status,
                "has_open": any(
                    m.status in ("Correction assigned", "Reopened") for m in m_list
                ),
                "note_present": bool(top.note),
                "trust": "student_confirmed_or_recorded",
            }
            latest_mistake_local = {
                "cause": top.cause,
                "status": top.status,
                "retest_needed": top.status in ("Correction assigned", "Reopened"),
                "attempt_id": top.origin_id,
            }

    # Latest submitted (non-locked) attempt context for why_wrong mode.
    latest_attempt_local = None
    if mode_key == "why_wrong" and concept:
        att = (
            Attempt.objects.filter(
                user=user,
                workspace=workspace,
                submitted__isnull=False,
                invalid=False,
                question__concept_id=concept.pk,
            )
            .exclude(
                diagnostic_item__isnull=False,
                diagnostic_item__session__ended=None,
            )
            .select_related("question")
            .order_by("-submitted", "-pk")
            .first()
        )
        if att:
            latest_attempt_local = {
                "correct": att.correct,
                "confidence": att.confidence,
                "purpose": att.question.purpose,
                "independent": att.independent,
            }

    # Lightweight plan & coaching flags (student-reported context, never mastery).
    plan = (
        StudyPlan.objects.filter(user=user, workspace=workspace, day=today)
        .order_by("-generation")
        .first()
    )
    coaching_backlog = CoachingActivity.objects.filter(
        enrollment__user=user,
        enrollment__workspace=workspace,
        enrollment__active=True,
        cancelled=False,
        progress__in=("Missed", "Partial", "In progress"),
    ).exists()
    coaching_today = CoachingActivity.objects.filter(
        enrollment__user=user,
        enrollment__workspace=workspace,
        enrollment__active=True,
        cancelled=False,
        start__date=today,
    ).count()
    plan_info = {
        "exists": bool(plan),
        "generation": plan.generation if plan else None,
        "coaching_today": coaching_today,
        "coaching_backlog": coaching_backlog,
        "trust": "student_reported_or_planned",
    }

    memory = (
        memory_snapshot(
            user,
            workspace,
            session=session,
            max_turns=spec.max_history_turns,
            max_bytes=spec.max_history_bytes,
        )
        if include_memory
        else {
            "enabled": False,
            "revision": 0,
            "turns": [],
            "summary": None,
            "notes": [],
            "trust": "unverified_memory",
        }
    )

    academic_ready = workspace in ("Demo", "Preview") or bool(dx.policy()["ready"])

    local = {
        "workspace": workspace,
        "academic_ready": academic_ready,
        "syllabus_version": version.pk
        if version
        else ("demo-v1" if workspace == "Demo" else None),
        "concept": (
            {
                "code": concept.pk,
                "name": concept.name,
                "subject": concept.subject,
                "chapter": concept.chapter,
            }
            if concept
            else None
        ),
        "mastery": mastery_info,
        "revision": revision_info,
        "diagnostic": diagnostic_finding,
        "prerequisites": prereqs,
        "prerequisite_gaps": prereq_gaps,
        "mistakes": mistake_info,
        "latest_mistake": latest_mistake_local,
        "latest_attempt": latest_attempt_local,
        "plan": plan_info,
        "preferences": {
            "language": pref.language,
            "difficulty": pref.difficulty,
            "hint_style": pref.hint_style,
            "memory_enabled": pref.memory_enabled,
        },
        "memory": memory,
    }

    # Strictly minimized DTO: zero PII, zero attempt/user IDs, zero free text,
    # zero memory notes, zero batch names or marks. Still classified PRIVATE!
    external_safe = {
        "language": pref.language,
        "difficulty": pref.difficulty,
        "hint_style": pref.hint_style,
        "concept_code": concept.pk if concept else None,
        "mastery_state": mastery_info["state"],
        "sufficient": mastery_info["sufficient"],
        "retained": mastery_info["retained"],
        "reopened": mastery_info["reopened"],
        "conflict": mastery_info["conflict"],
        "overdue_bucket": _bucket_overdue(mastery_info["overdue"]),
        "interval_bucket": _bucket_interval(mastery_info["interval"]),
        "diagnostic_state": diagnostic_finding["state"] if diagnostic_finding else None,
        "mistake_count_bucket": _bucket_count(mistake_info["count"]),
        "mistake_cause": mistake_info["latest_cause"],
        "corrective_status": mistake_info["latest_status"],
        "revision_purpose": revision_info["required"],
        "prereq_gap_codes": [p["code"] for p in prereq_gaps[:5]],
        "plan_exists": plan_info["exists"],
        "coaching_backlog_flag": coaching_backlog,
    }

    fingerprint = _fingerprint(
        {
            "workspace": workspace,
            "concept": concept.pk if concept else None,
            "mastery_state": mastery_info["state"],
            "sufficient": mastery_info["sufficient"],
            "mistakes": mistake_info["count"],
            "prereq_gaps": [p["code"] for p in prereq_gaps],
            "memory_revision": memory["revision"],
            "syllabus": local["syllabus_version"],
            "mode": mode_key,
        }
    )

    return {
        "local": local,
        "external_safe": external_safe,
        "fingerprint": fingerprint,
        "data_class": DataClass.PRIVATE,
    }
