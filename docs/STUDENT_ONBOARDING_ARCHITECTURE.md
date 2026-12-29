# Student Onboarding Architecture

- **Auth Entry:** Invite-only registration (`/register/`) → email verification (`/verify-email/`) → automatic redirect to `/onboarding/`. Legacy username-only accounts (`normalized_email=None`) remain unaffected.
- **Persistent Model:** `StudentOnboarding` (`current_step: 1..9`, `completed_steps`, `full_name`, `age_band`, `class_status`, `preparation_mode`, `resources`, `difficulties`, `previous_attempts_count`, `provisional_exam_date`, `selected_capacity_hours`, `preferred_study_period`, `rest_days`, confirmation timestamps).
- **Attempt History Model:** `PreviousNeetAttempt` (owner-scoped, unique `(user, attempt_number)`, nullable scores/rank).
- **Confidence Model:** `ChapterConfidence` (`status`: `unanswered|not_studied|unsure|rated`; `study_state`: `not_started|forgotten|studying|partial|revising|completed`; DB `CheckConstraint` keeps `confidence=NULL` for non-rated states and `0..100` for `rated`).
- **Baseline Snapshot Model:** `BaselineReportSnapshot` (immutable versioned JSON per `(user, workspace, version)`).
- **Resume Support:** Every step saves atomically; logging out and signing back in resumes the exact next incomplete step via `/onboarding/`.
