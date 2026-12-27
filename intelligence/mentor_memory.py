"""Owner- and workspace-scoped conversation memory, strictly separate from mastery."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from study.locking import lock_student
from study.models import Concept

from .mentor_modes import DIFFICULTIES, HINT_STYLES, LANGUAGES, MODES
from .models import (
    MentorFeedback,
    MentorMemoryNote,
    MentorPreference,
    MentorSession,
    MentorSummary,
    MentorTurn,
)
from .providers import Failure
from .retrieval import unsafe

VALID_WORKSPACES = ("Demo", "Reviewed")
MAX_NOTE_LEN = 500
MAX_SUMMARY_LEN = 1500
MAX_TITLE_LEN = 120
MAX_FEEDBACK_NOTE = 300
MAX_TURN_CONTENT = 4000
SUMMARY_INTERVAL = 6


def _check_scope(user, workspace):
    if (
        not user
        or not user.is_active
        or not user.pk
        or workspace not in VALID_WORKSPACES
    ):
        raise Failure("denied")


def get_preferences(user) -> MentorPreference:
    pref = MentorPreference.objects.filter(owner=user).first()
    if pref:
        return pref
    lang = "Hinglish"
    if hasattr(user, "profile") and user.profile.language in LANGUAGES:
        lang = user.profile.language
    return MentorPreference(owner=user, language=lang)


@transaction.atomic
def update_preferences(
    user,
    *,
    language=None,
    difficulty=None,
    hint_style=None,
    memory_enabled=None,
) -> MentorPreference:
    if not user or not user.is_active or not user.pk:
        raise Failure("denied")
    lock_student(user)
    pref, _ = MentorPreference.objects.get_or_create(
        owner=user,
        defaults={
            "language": (
                user.profile.language
                if hasattr(user, "profile") and user.profile.language in LANGUAGES
                else "Hinglish"
            )
        },
    )
    if language is not None:
        if language not in LANGUAGES:
            raise Failure("invalid")
        pref.language = language
    if difficulty is not None:
        if difficulty not in DIFFICULTIES:
            raise Failure("invalid")
        pref.difficulty = difficulty
    if hint_style is not None:
        if hint_style not in HINT_STYLES:
            raise Failure("invalid")
        pref.hint_style = hint_style
    if memory_enabled is not None:
        if type(memory_enabled) is not bool:
            raise Failure("invalid")
        pref.memory_enabled = memory_enabled
    pref.save()
    return pref


def _retention_deadline(at=None):
    days = getattr(settings, "ORBIT_MENTOR_RETENTION_DAYS", 90)
    return (at or timezone.now()) + timedelta(days=days)


def list_sessions(user, workspace, *, include_archived=True):
    _check_scope(user, workspace)
    statuses = ("active", "archived") if include_archived else ("active",)
    return list(
        MentorSession.objects.filter(
            owner=user, workspace=workspace, status__in=statuses
        )
        .select_related("concept", "summary")
        .order_by("-updated", "-pk")[:50]
    )


def get_session(user, workspace, session_id):
    _check_scope(user, workspace)
    return (
        MentorSession.objects.filter(owner=user, workspace=workspace, pk=session_id)
        .exclude(status="deleted")
        .select_related("concept", "summary")
        .first()
    )


@transaction.atomic
def create_session(
    user,
    workspace,
    mode="learn_basics",
    *,
    concept=None,
    title="",
    syllabus_version="",
) -> MentorSession:
    _check_scope(user, workspace)
    if mode not in MODES:
        raise Failure("invalid")
    if concept is not None and not isinstance(concept, Concept):
        concept = Concept.objects.filter(pk=concept).first()
    clean_title = (title or "").strip()[:MAX_TITLE_LEN] or MODES[mode].label
    if unsafe(clean_title):
        raise Failure("invalid")
    lock_student(user)
    return MentorSession.objects.create(
        owner=user,
        workspace=workspace,
        concept=concept,
        mode=mode,
        syllabus_version=(syllabus_version or "")[:50],
        title=clean_title,
        status="active",
        expires=_retention_deadline(),
    )


def recent_turns(session, *, limit=6, max_bytes=2400):
    """Return bounded, chronological recent turns safe for local context."""
    rows = list(
        MentorTurn.objects.filter(session=session, redacted=False)
        .exclude(status__in=("disabled", "quota", "busy", "cooldown"))
        .order_by("-position")[: max(0, min(limit, 20))]
    )
    selected = []
    total = 0
    for turn in rows:
        size = len((turn.content or "").encode("utf-8"))
        if selected and total + size > max_bytes:
            break
        if size > max_bytes:
            continue
        selected.append(turn)
        total += size
    selected.reverse()
    return selected


def memory_snapshot(user, workspace, session=None, *, max_turns=6, max_bytes=2400):
    """Read-only memory bundle explicitly labeled unverified (never mastery)."""
    _check_scope(user, workspace)
    pref = get_preferences(user)
    if not pref.memory_enabled:
        return {
            "enabled": False,
            "revision": session.memory_revision if session else 0,
            "turns": [],
            "summary": None,
            "notes": [],
            "trust": "unverified_memory",
        }
    turns = []
    summary = None
    concept_id = session.concept_id if session else None
    if session:
        if session.owner_id != user.pk or session.workspace != workspace:
            raise Failure("denied")
        for t in recent_turns(session, limit=max_turns, max_bytes=max_bytes):
            if not unsafe(t.content):
                turns.append(
                    {
                        "position": t.position,
                        "role": t.role,
                        "mode": t.mode,
                        "content": t.content,
                        "evidence_flag": t.evidence_flag,
                    }
                )
        s_obj = MentorSummary.objects.filter(session=session).first()
        if s_obj and s_obj.text and not unsafe(s_obj.text):
            summary = {
                "text": s_obj.text,
                "user_edited": s_obj.user_edited,
                "source_turn_max": s_obj.source_turn_max,
                "trust": "unverified_memory",
            }
    notes_qs = MentorMemoryNote.objects.filter(
        owner=user, workspace=workspace, active=True
    ).order_by("-updated", "-pk")
    if concept_id:
        from django.db.models import Q

        notes_qs = notes_qs.filter(Q(concept_id=concept_id) | Q(concept__isnull=True))
    notes = []
    for n in notes_qs[:10]:
        if not unsafe(n.text):
            notes.append(
                {
                    "id": n.pk,
                    "kind": n.kind,
                    "concept": n.concept_id,
                    "text": n.text,
                    "trust": "student_preference"
                    if n.kind == "preference"
                    else "unverified_note",
                }
            )
    return {
        "enabled": True,
        "revision": session.memory_revision if session else 0,
        "turns": turns,
        "summary": summary,
        "notes": notes,
        "trust": "unverified_memory",
    }


def _next_position(session):
    latest = session.turns.aggregate(m=Max("position"))["m"]
    return (latest or 0) + 1


@transaction.atomic
def append_exchange(
    session,
    user,
    workspace,
    *,
    student_text,
    mode,
    language,
    mentor_result,
    request_id=None,
    context_fingerprint="",
    usage=None,
):
    """Atomically store student + mentor turns with idempotent request_id guard."""
    _check_scope(user, workspace)
    lock_student(user)
    locked = (
        MentorSession.objects.select_for_update()
        .filter(owner=user, workspace=workspace, pk=session.pk)
        .exclude(status="deleted")
        .first()
    )
    if not locked:
        raise Failure("denied")
    if request_id:
        existing = (
            MentorTurn.objects.filter(
                session=locked, request_id=request_id, role="mentor"
            ).first()
            or MentorTurn.objects.filter(
                session=locked, request_id=f"{request_id}:student", role="student"
            ).first()
        )
        if existing and existing.role == "mentor":
            return existing, False
    pos = _next_position(locked)
    student_clean = (student_text or "").strip()[:MAX_TURN_CONTENT]
    MentorTurn.objects.create(
        session=locked,
        position=pos,
        role="student",
        mode=mode,
        language=language,
        content=student_clean,
        request_id=f"{request_id}:student" if request_id else None,
        context_fingerprint=context_fingerprint,
        status="ok",
        evidence_flag=False,
    )
    mentor_text = (
        mentor_result.get("explanation") or mentor_result.get("message") or ""
    )[:MAX_TURN_CONTENT]
    mentor_turn = MentorTurn.objects.create(
        session=locked,
        position=pos + 1,
        role="mentor",
        mode=mode,
        language=language,
        content=mentor_text,
        request_id=request_id or None,
        payload=mentor_result,
        citations=mentor_result.get("citations") or [],
        context_fingerprint=context_fingerprint,
        proposal=mentor_result.get("proposed_actions") or [],
        status=mentor_result.get("status", "ok"),
        usage=usage,
        model_identity=mentor_result.get("model", ""),
        evidence_flag=bool(mentor_result.get("evidence_available")),
    )
    locked.mode = mode
    locked.expires = _retention_deadline()
    if (
        locked.title
        in ("New tutoring session", MODES.get(mode, MODES["learn_basics"]).label)
        and student_clean
    ):
        locked.title = student_clean[:60]
    locked.save(update_fields=["mode", "expires", "title", "updated"])
    if (mentor_turn.position // 2) % SUMMARY_INTERVAL == 0:
        refresh_summary(locked, force=False)
    return mentor_turn, True


@transaction.atomic
def refresh_summary(session, *, force=False):
    """Deterministic rolling summary. Preserves uncertainty; respects user edits."""
    summary, _ = MentorSummary.objects.get_or_create(session=session)
    if summary.user_edited and not force:
        return summary
    turns = list(
        MentorTurn.objects.filter(
            session=session, redacted=False, status="ok"
        ).order_by("-position")[:12]
    )
    turns.reverse()
    if not turns:
        summary.text = ""
        summary.source_turn_max = 0
        summary.user_edited = False
        summary.save()
        return summary
    modes_seen = sorted({t.mode for t in turns if t.role == "mentor"})
    cited = sum(bool(t.evidence_flag) for t in turns if t.role == "mentor")
    topics = [t.content[:80].replace("\n", " ") for t in turns if t.role == "student"][
        -3:
    ]
    text = (
        f"Unverified tutoring summary (not mastery evidence). "
        f"Modes: {', '.join(modes_seen) or 'none'}. "
        f"Source-grounded mentor replies: {cited}. "
        f"Recent prompts: {' | '.join(topics)}"
    )[:MAX_SUMMARY_LEN]
    summary.text = text
    summary.concept_codes = [session.concept_id] if session.concept_id else []
    summary.source_turn_max = max(t.position for t in turns)
    summary.user_edited = False
    summary.save()
    return summary


@transaction.atomic
def edit_summary(user, workspace, session_id, text) -> MentorSummary:
    _check_scope(user, workspace)
    clean = (text or "").strip()
    if len(clean) > MAX_SUMMARY_LEN or unsafe(clean):
        raise Failure("invalid")
    lock_student(user)
    session = (
        MentorSession.objects.select_for_update()
        .filter(owner=user, workspace=workspace, pk=session_id)
        .exclude(status="deleted")
        .first()
    )
    if not session:
        raise Failure("denied")
    summary, _ = MentorSummary.objects.get_or_create(session=session)
    summary.text = clean
    summary.user_edited = True
    summary.save(update_fields=["text", "user_edited", "updated"])
    session.memory_revision += 1
    session.save(update_fields=["memory_revision", "updated"])
    return summary


def list_notes(user, workspace):
    _check_scope(user, workspace)
    return list(
        MentorMemoryNote.objects.filter(owner=user, workspace=workspace)
        .select_related("concept")
        .order_by("-active", "-updated", "-pk")[:50]
    )


@transaction.atomic
def add_note(
    user, workspace, text, kind="preference", concept=None
) -> MentorMemoryNote:
    _check_scope(user, workspace)
    clean = (text or "").strip()
    if (
        not clean
        or len(clean) > MAX_NOTE_LEN
        or kind not in ("preference", "confusion_note", "goal_note")
        or unsafe(clean)
    ):
        raise Failure("invalid")
    if concept is not None and not isinstance(concept, Concept):
        concept = Concept.objects.filter(pk=concept).first()
    lock_student(user)
    from django.db.models import F

    note = MentorMemoryNote.objects.create(
        owner=user, workspace=workspace, concept=concept, kind=kind, text=clean
    )
    MentorSession.objects.filter(owner=user, workspace=workspace).exclude(
        status="deleted"
    ).update(memory_revision=F("memory_revision") + 1)
    return note


@transaction.atomic
def toggle_note(user, workspace, note_id, active: bool) -> MentorMemoryNote:
    from django.db.models import F

    _check_scope(user, workspace)
    lock_student(user)
    note = MentorMemoryNote.objects.filter(
        owner=user, workspace=workspace, pk=note_id
    ).first()
    if not note:
        raise Failure("denied")
    note.active = bool(active)
    note.save(update_fields=["active", "updated"])
    MentorSession.objects.filter(owner=user, workspace=workspace).exclude(
        status="deleted"
    ).update(memory_revision=F("memory_revision") + 1)
    return note


@transaction.atomic
def delete_note(user, workspace, note_id):
    _check_scope(user, workspace)
    lock_student(user)
    deleted, _ = MentorMemoryNote.objects.filter(
        owner=user, workspace=workspace, pk=note_id
    ).delete()
    if not deleted:
        raise Failure("denied")
    from django.db.models import F

    MentorSession.objects.filter(owner=user, workspace=workspace).exclude(
        status="deleted"
    ).update(memory_revision=F("memory_revision") + 1)


@transaction.atomic
def archive_session(user, workspace, session_id):
    _check_scope(user, workspace)
    lock_student(user)
    updated = (
        MentorSession.objects.filter(owner=user, workspace=workspace, pk=session_id)
        .exclude(status="deleted")
        .update(status="archived", updated=timezone.now())
    )
    if not updated:
        raise Failure("denied")


@transaction.atomic
def delete_session(user, workspace, session_id, *, purge=True):
    """Delete a session. Hard-purges turns/summary/feedback while preserving Usage."""
    _check_scope(user, workspace)
    lock_student(user)
    session = MentorSession.objects.filter(
        owner=user, workspace=workspace, pk=session_id
    ).first()
    if not session:
        raise Failure("denied")
    if purge:
        session.delete()
    else:
        session.status = "deleted"
        session.memory_revision += 1
        session.save(update_fields=["status", "memory_revision", "updated"])


@transaction.atomic
def clear_all_memory(user, workspace):
    """Erase all mentor sessions, summaries, turns, feedback and notes for owner+workspace."""
    _check_scope(user, workspace)
    lock_student(user)
    MentorMemoryNote.objects.filter(owner=user, workspace=workspace).delete()
    MentorSession.objects.filter(owner=user, workspace=workspace).delete()


@transaction.atomic
def purge_expired(user, workspace, *, at=None) -> int:
    _check_scope(user, workspace)
    lock_student(user)
    cutoff = at or timezone.now()
    count, _ = MentorSession.objects.filter(
        owner=user, workspace=workspace, expires__lte=cutoff
    ).delete()
    return count


@transaction.atomic
def record_feedback(
    user, workspace, turn_id, rating, difficulty="", note=""
) -> MentorFeedback:
    _check_scope(user, workspace)
    if rating not in ("helpful", "unclear", "wrong", "unsafe"):
        raise Failure("invalid")
    if difficulty not in ("", "too_easy", "just_right", "too_hard"):
        raise Failure("invalid")
    clean = (note or "").strip()
    if len(clean) > MAX_FEEDBACK_NOTE or unsafe(clean):
        raise Failure("invalid")
    lock_student(user)
    turn = (
        MentorTurn.objects.select_related("session")
        .filter(
            pk=turn_id,
            role="mentor",
            session__owner=user,
            session__workspace=workspace,
        )
        .exclude(session__status="deleted")
        .first()
    )
    if not turn:
        raise Failure("denied")
    fb, _ = MentorFeedback.objects.update_or_create(
        turn=turn,
        defaults={"rating": rating, "difficulty": difficulty, "note": clean},
    )
    return fb
