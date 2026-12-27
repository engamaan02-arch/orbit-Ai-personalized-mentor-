# Mentor Memory Policy (Phase 5B)

## Core rule: Memory ≠ Academic Evidence

Conversation history, summaries, preferences, and memory notes exist solely to keep tutoring coherent and respectful of student preferences. **They never establish mastery, resolve mistakes, change grades, or influence deterministic assessment scoring.**

| Tier | Model | Trust label | Editable | Deletable |
| --- | --- | --- | --- | --- |
| Preferences | `MentorPreference` | `student_preference` | Yes | Reset anytime |
| Active turns | `MentorTurn` (bounded window: `<= 6` turns, `<= 2400` bytes) | `conversation_memory` (unverified) | Immutable per turn | Yes (session or clear-all) |
| Rolling summary | `MentorSummary` (refreshed every 6 turns) | `unverified_memory` | Yes (`user_edited=True` blocks auto-overwrite) | Yes |
| Tutoring notes | `MentorMemoryNote` (`preference`, `confusion_note`, `goal_note`) | `student_preference` / `unverified_note` | Pause/resume/delete | Yes |
| Verified evidence | `study.*` read-only | `verified_evidence` (or `demo_unverified` in Demo) | Read-only in Mentor | Managed by `study` |

## Isolation & privacy

- Every read and write requires both `owner=user` and `workspace` (`Demo` or `Reviewed`). `Independent` workspace is blocked.
- Demo conversations and notes never leak into Reviewed explanations.
- Memory notes and summaries are **excluded from `external_safe`** DTOs and never sent to Groq or Gemini.
- Recalled turns, summaries, and notes are re-screened through `intelligence.retrieval.unsafe()` before entering context.

## Retention & deletion

- Default session expiry: **`ORBIT_MENTOR_RETENTION_DAYS`** (default `90`, clamped `7–365`). Updated on each new exchange.
- `purge_expired(user, workspace)` deletes expired sessions and cascades turns, summaries, and feedback.
- `delete_session(user, workspace, id, purge=True)` removes turns, summary, and feedback immediately while keeping anonymized quota accounting (`intelligence.Usage`) intact (`on_delete=SET_NULL`).
- `clear_all_memory(user, workspace)` wipes all sessions and notes for that owner + workspace inside an atomic `lock_student()` transaction.
- Account deletion (`study.views.erase`) cascades through `on_delete=CASCADE`.
- Changing notes or editing a summary increments `MentorSession.memory_revision`.

## Idempotency & concurrency

- `MentorTurn` enforces `UniqueConstraint(["session", "position"])` and `UniqueConstraint(["session", "request_id"], condition=Q(request_id__isnull=False))`.
- `append_exchange()` acquires `lock_student(user)` before `select_for_update()` on `MentorSession`, and `mentor.ask()` performs an early `request_id` check before `dispatch()` so retries neither duplicate turns nor burn extra quota.
