# Phase 5B Implementation Plan — Intelligent AI Mentor

**Status:** Phases **5B.1–5B.6 complete** (`582/582` isolated dual-backend baseline; controlled upgrades applied to personal SQLite and Supabase dev — **31 migrations / 51 tables**, `ORBIT_AI_MODE=off`). See [PHASE_5B6_MIGRATION_ACCEPTANCE.md](PHASE_5B6_MIGRATION_ACCEPTANCE.md) and [PHASE_5B_HANDOFF.md](PHASE_5B_HANDOFF.md). **Phase 5B.7 external/academic pilot remains blocked.**  
**Date:** 28 December 2026  
**Baseline:** `study.0011_coaching` + `intelligence.0001_foundation` (30 migrations on local SQLite and Supabase dev). Phase 5A.6 targeted offline checks recorded **139/139 passed** (`68` SQLite + `68` PostgreSQL + `3` native pgvector), overlapping the historical Phase 5A.5 full suite (**533/533**).  
**Hard constraints:** API budget **₹0**, Gemini student-facing activation **blocked** by provider minor-audience terms, Groq unpaid/student privacy transfer **unapproved**, academic pilot **blocked** (zero approved questions, passages, or reviewed dependencies).

---

## 1. Architecture overview

Phase 5B adds a thin, **orchestration-only mentor layer inside the existing `intelligence` app** rather than a new Django app or duplicate learning engine. It turns existing deterministic evidence, authorized passages, and guarded provider routing into structured, multi-turn tutoring without ever writing grades, mastery, approvals, or study plans directly.

```mermaid
flowchart TB
    U["Authenticated Student (/mentor/)"] --> V["intelligence/mentor_views.py"]
    V --> O["intelligence/mentor.py (Orchestrator)"]
    O --> G["Active Assessment & Scope Guard"]
    O --> C["intelligence/mentor_context.py (Minimized Context Builder)"]
    O --> M["intelligence/mentor_memory.py (Session & Preference Memory)"]
    O --> R["intelligence/retrieval.py + documents.py (Authorized RAG)"]
    O --> P["intelligence/mentor_modes.py (9 Teaching Modes + Output Schemas)"]
    O --> GW["intelligence/gateway.py (Quota, Circuit, DataClass, Audit)"]
    GW --> PR["intelligence/providers.py (Offline default; external gated)"]
    O --> VAL["Response, Citation & Answer-Leak Validator"]
    C -. "read-only" .-> S["Existing study services (mastery, revision, diagnostics, planner, coaching, graph, engine)"]
    V --> DB[("Existing SQLite / PostgreSQL + additive intelligence.0002_mentor")]
```

### Design invariants
1. **Single source of truth:** `study` remains authoritative for attempts, grading, mistakes, mastery, retention, diagnostics, syllabus graph, plans, and coaching. The mentor only reads and proposes.
2. **Fail-closed privacy & rights:** Every turn derives `user` and `workspace` from Django auth/session (`Demo` or `Reviewed`; `Independent` denied). Missing rights, active/paused assessments, disabled AI, or exhausted quota return safe deterministic states with zero fabrication.
3. **Structured tutoring, not free-form chat:** Every mode defines an explicit input allowlist, required evidence policy, strict JSON output schema, and fallback behavior.
4. **Offline-first:** Phase 5B ships and passes acceptance end-to-end on the offline deterministic adapter and mocked external transports first. Student-facing live inference remains disabled until legal, privacy, quota, and academic gates clear.
5. **No unnecessary dependencies:** Reuse Django 5.2, standard library (`json`, `hashlib`, `re`, `unicodedata`, `http.client`), existing `pypdf`, `psycopg[binary]`, and vendored KaTeX (`trust: false`). No LangChain, SDK sprawl, or external JS frameworks.

---

## 2. Existing services to reuse (zero duplication)

| Domain | Reuse exactly | Purpose in Mentor | Never duplicate |
| --- | --- | --- | --- |
| Identity & workspace | `LoginRequiredMiddleware`, `request.session["workspace"]`, `study.content.MODES`, `intelligence.gateway.validate_owner` | Auth, active user check, `Demo`/`Reviewed` gate | Owner IDs from prompts or client payloads |
| Assessment lock | `Attempt.objects.filter(submitted=None)` and `DiagnosticSession.objects.filter(ended=None)` (incl. paused), `intelligence.rag.guard` | Hard-block answers/hints during active independent assessments | Separate lock flags |
| Mastery & evidence | `study.mastery.states(user, mode, code=...)`, `catalog(mode)` | Concept state, `sufficient`, `retention`, `retained`, `reopened`, `conflict`, `ready`, `overdue`, `misses`, `corrective` | Recomputing mastery or confidence weights |
| Revision & next task | `study.revision.plan(user, mode, code=...)`, `study.engine.queue(user, mode)` | Actionable/upcoming/blocked status, `priority`, `blocks`, estimated seconds | Independent revision scheduler |
| Diagnostics | `study.diagnostic_report.current(user, mode, version)` | Released concept findings (`Confirmed difficulty`, `Repeated difficulty`, `Suspected weakness`, `Observed strength`) | Unreleased/open diagnostic reads |
| Knowledge graph | `study.knowledge.Tree(version)`, `study.graph.Graph.reviewed(version, mapping).direct(code)` | Reviewed `Required` prerequisites and placement citations | Heuristic/unreviewed edge traversal |
| Mistakes | `study.models.Mistake` scoped by `origin__user`, `origin__workspace`, `origin__invalid=False` | Confirmed/unclassified `cause`, status, recurrence count for `mistake` / `why_wrong` modes | AI-assigned permanent error labels |
| Planner & coaching | `study.planner.build(user, mode)` (read-only preview) or latest `StudyPlan`, `study.coaching.records(user, mode)` | Plan generation, capacity summary, upcoming coaching class/backlog context (flagged as student-reported) | Direct plan or coaching writes |
| RAG & documents | `intelligence.documents.scope_docs`, `intelligence.retrieval.retrieve` | Permission-gated keyword/semantic/hybrid chunk retrieval, live revocation checks, portable cosine / `orbit_vector` pgvector | Custom vector search or URL scraping |
| Gateway & budgets | `intelligence.gateway.dispatch`, `reserve`, `finish`, `limits`, `Gate`, `Usage` | Serialized quota reservations, cooldowns, circuits, token/byte limits, redacted audit logs | Parallel provider billing or retry loops |
| Provider registry | `intelligence.providers.Model`, `Profile`, `DataClass`, `Provider`, `resolve`, `acceptance_routes` | Immutable model metadata, data classification gate, pluggable adapters | Hardcoded model names in views |
| Math rendering | `study/static/math.js` + vendored KaTeX (`trust: false`) | Safe equation rendering for physics/chemistry explanations | `|safe` or raw HTML/Markdown injection |
| Serialization lock | `study.locking.lock_student` | Owner-level locking inside `@transaction.atomic` writes on PostgreSQL | Unserialized first-row inserts |

---

## 3. Proposed models and migration (`intelligence.0002_mentor`)

All changes are **strictly additive** inside `intelligence`, preserving `study.*` and `intelligence.0001_foundation` untouched. Apply only on disposable databases during development; persistent SQLite/Supabase upgrades require a separate Phase 5B.x backup, restore, and rehearsal.

| Model | Purpose | Key fields & constraints |
| --- | --- | --- |
| `MentorPreference` | Owner-scoped tutoring defaults (editable & resettable) | `OneToOneField(User)`, `language` (`English\|Hindi\|Hinglish`), `difficulty` (`Foundational\|Standard\|Exam`), `hint_style` (`Socratic\|Direct`), `memory_enabled` (`bool`, default `True`), `updated`. |
| `MentorSession` | One scoped conversation thread | `owner` (FK User, `CASCADE`), `workspace` (`Demo\|Reviewed`), `concept` (nullable FK `study.Concept`, `PROTECT`), `mode` (slug, 9 modes), `syllabus_version` (slug, blank), `title` (<=120 chars), `status` (`active\|archived\|deleted`), `memory_revision` (`PositiveIntegerField`), `created`, `updated`, `expires` (nullable UTC timestamp). Index `(owner, workspace, status, -updated)`. |
| `MentorTurn` | Immutable-ordered turn record; **not academic evidence** | `session` (FK `MentorSession`, `CASCADE`), `position` (`PositiveIntegerField`), `role` (`student\|mentor\|system_notice`), `mode` (slug), `language`, `content` (bounded text, `<=4000` chars), `citations` (`JSONField`, live-revalidated on read), `context_fingerprint` (`CharField(64)`), `proposal` (`JSONField`, nullable non-executing action hint), `status` (`ok\|refused\|insufficient\|disabled\|quota\|unavailable\|invalid`), `usage` (nullable FK `intelligence.Usage`, `SET_NULL`), `model_identity` (slug/str), `evidence_flag` (`bool`), `redacted` (`bool`), `created`. `UniqueConstraint(["session", "position"])`. |
| `MentorSummary` | Editable, rolling session summary for bounded context | `session` (OneToOne `MentorSession`, `CASCADE`), `text` (`<=1500` chars), `concept_codes` (`JSONField`), `source_turn_max` (`PositiveIntegerField`), `user_edited` (`bool`), `updated`. Marked `unverified_memory=True` on read. |
| `MentorMemoryNote` | Explicit student-confirmed or corrected tutoring notes (e.g., "prefer vector diagram intuition") | `owner` (FK User, `CASCADE`), `workspace` (`Demo\|Reviewed`), `concept` (nullable FK `study.Concept`, `PROTECT`), `kind` (`preference\|confusion_note\|goal_note`), `text` (`<=500` chars), `active` (`bool`), `created`, `updated`. **Never feeds `study.mastery` or `study.diagnostics`.** |
| `MentorFeedback` | Optional lightweight rating for evaluation | `turn` (OneToOne `MentorTurn`, `CASCADE`), `rating` (`helpful\|unclear\|wrong\|unsafe`), `note` (`<=300` chars), `created`. |

**Explicitly excluded from schema (for now):**
- No `StudentMediaUpload` table until multimedia security, storage lifecycle, and provider terms are separately approved.
- No persisted system prompts or raw provider payloads/reasoning traces.
- No write FK from `intelligence` back into `study.Attempt`, `study.Mistake`, `study.GradeChange`, `study.StudyPlan`, or `study.Question`.

---

## 4. Service boundaries

Keep each module single-responsibility and easy to test offline:

| Module (new inside `intelligence/`) | Responsibility | Inputs → Outputs |
| --- | --- | --- |
| `mentor_modes.py` | Declarative registry of all 9 teaching modes: allowed `DataClass`, required evidence flag, max history turns, response JSON schema, fallback message, hint-ladder state rules | `(mode)` → `ModeSpec` |
| `mentor_context.py` | Read-only minimized context builder from `study` services. Computes SHA-256 `context_fingerprint`, attaches trust labels (`measured`, `self_reported`, `unverified_memory`), strips all PII/raw text | `(user, workspace, concept_code, mode, session)` → `LocalContext` + `ExternalSafeContext` |
| `mentor_memory.py` | Session creation, turn append (`lock_student`), bounded window selection, summary refresh/edit, memory note CRUD, soft-delete + hard-purge, retention expiry | `(user, workspace, ...)` → memory DTOs |
| `mentor_validate.py` | Strict JSON schema validator (no duplicate keys, no extra fields), live citation resolver (`scope_docs` recheck), answer-leak check against active/reserved `Question` rows, injection screening (`retrieval.unsafe`), safe action-proposal allowlist | `(raw_reply, mode_spec, chunks, user)` → validated DTO or `Failure` |
| `mentor.py` | Orchestrator: auth/workspace → assessment lock → unsafe check → retrieval → context → provider routing via `gateway.dispatch` → validate → live recheck → atomic turn save → response | `(user, workspace, session_id, message, mode, language, ...)` → `MentorResponse` |
| `mentor_views.py` | Authenticated Django views for `/mentor/` (conversation, mode/language switch, history, memory edit/delete, preference form, feedback). `never_cache`, `sensitive_post_parameters`, CSRF | HTTP → HTML / JSON |

**Strict write separation:** `mentor.py` may write **only** to `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorFeedback`, and `Usage`/`Gate` (via `gateway.dispatch`). Action suggestions (e.g., *"Open a fresh retest for Ohm's Law"*, *"Preview updated study plan"*) render as links/buttons targeting existing `study` POST flows with normal confirmations, CSRF, and freshness checks.

---

## 5. Student intelligence integration & data minimization

| Signal | Source service | Stays inside Orbit only (never sent externally) | Allowed in `ExternalSafeContext` (only if an external provider is legally eligible & approved) |
| --- | --- | --- | --- |
| Identity | `User`, `Profile` | Name, username, email, user PK, `exam_year`, `target`, `background`, `routine`, `preferences`, `coaching` text | **Nothing.** Only coarse `language` (`English\|Hindi\|Hinglish`) and `difficulty` enum. |
| Mastery state | `study.mastery.states` | `events`, `supporting` attempt IDs, exact timestamps, `policy` internals | Coarse enum per target concept: `state` (`Unassessed\|Learning\|Developing\|...`), `sufficient` (bool), `retained` (bool), `reopened` (bool), `conflict` (bool), `overdue_bucket` (`none\|due\|gt7d`). |
| Diagnostic findings | `study.diagnostic_report.current` | Session ID, raw item selections, active/paused sessions, response times, `probes` attempt IDs | Only after session closure: coarse finding enum (`Confirmed difficulty`, `Observed strength`, etc.) for the target concept code. |
| Recent mistakes | `study.models.Mistake` | Student free-text `note`, question stem/options/key, `origin` attempt ID, `legacy` JSON | Controlled `cause` enum (e.g. `Formula recall failure`, `Calculation error`, `Unclassified`) and coarse count bucket (`0\|1\|2+`). |
| Corrective progress | `study.engine.queue` / `Mistake.status` | Specific retest question ID, guided question ID | Status enum (`none\|correction_assigned\|provisionally_resolved\|reopened`). |
| Revision history | `study.revision.plan` | Full `reasons` prose if containing internal IDs, exact schedule timestamps | `ready` (bool), `required_purpose` enum (`Diagnostic\|Retest\|Retention\|Practice\|none`), `interval_bucket` (`none\|short\|medium\|long`). |
| Current study plan | `StudyPlan` / `study.planner.build` | Full snapshot, dates, windows, commitments, overrides, free text | Coarse status (`plan_exists` bool, `deferred_count_bucket`, `today_group_focus` enum). |
| Coaching schedule | `study.coaching.records` | Provider/batch names, lecture titles, external IDs, URLs, marks/scores, free-text outcome | `reported_backlog_flag` (bool) and `unverified_score_warning` (bool) only when mode is `planning` or explicitly requested. Marked **student-reported**. |
| Concept dependencies | `study.graph.Graph.reviewed` | Unreviewed/candidate edges, staff notes | Reviewed `Required` direct prerequisite concept names/codes for the active concept only, with `sufficient` boolean. |
| Learning preferences | `MentorPreference` + `Profile.language` | Raw `Profile.preferences` free text | Enum values: `language`, `difficulty`, `hint_style`. |
| Retrieved passages | `intelligence.retrieval.retrieve` | Internal `Document`/`Chunk` PKs, `AcademicSource` internal notes | Exact retrieved passage text aliased as `C1..C3` (only for sources flagged permitted for external processing — currently **none** for real academic text!). |
| Memory notes | `MentorSummary`, `MentorMemoryNote` | Full history, unredacted raw user text, internal PKs | **Default: excluded externally.** Local offline orchestrator reads them for continuity; future external use requires explicit opt-in consent, PII redaction, and approved retention policy. |

**Data classification rule (`intelligence.providers.DataClass`):**
- Any payload carrying student mastery/mistakes/memory is classified **`DataClass.PRIVATE`** (or `SENSITIVE` if raw free text).
- Both existing external profiles (`GROQ`, `GEMINI`) allow **only `DataClass.SYNTHETIC`**. Therefore, `gateway.dispatch` **already fails closed** and blocks any real student payload from leaving Orbit!

---

## 6. Mentor memory architecture

### Memory tiers (strictly separated from verified evidence)

| Tier | Store | Scope | Lifecycle | Authority label |
| --- | --- | --- | --- | --- |
| Active turn window | `MentorTurn` (last `N=6` turns, max `2400` bytes) | `(owner, workspace, session)` | Session lifetime | `conversation_memory` (unverified) |
| Rolling summary | `MentorSummary` | `(owner, workspace, session)` | Refreshed explicitly or every 6 turns; editable by owner | `unverified_memory` |
| Persistent tutoring notes | `MentorMemoryNote` | `(owner, workspace, optional concept)` | Owner-created/confirmed; toggle inactive or delete anytime | `student_preference` / `unverified_note` |
| Academic state | `study.*` read-only | `(owner, workspace)` | Live read per turn, never cached as fact in memory | `verified_evidence` (or `Demo · unverified` in Demo) |

### Controls required
- **Workspace isolation:** Every read/write filters `(owner=request.user, workspace=mode)`. Switching `Demo ↔ Reviewed` switches visible sessions and memories. Demo memories never leak into Reviewed explanations.
- **Correction:** Student can edit `MentorSummary.text`, edit or deactivate any `MentorMemoryNote`, and change `MentorPreference`. Edited summary sets `user_edited=True` so automatic summarization never silently overwrites it.
- **Deletion:**
  - *Delete single session:* soft-deletes (`status="deleted"`) immediately from UI and retrieval, then purges turns/summary/notes on explicit "Purge now" or scheduled cleanup (keep `Usage` quota accounting anonymized/intact).
  - *Delete all mentor memory:* wipes all `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorFeedback` for `(owner, workspace)` inside `@transaction.atomic` with `lock_student`.
  - *Account deletion (`study.views.erase`):* cascades automatically via `on_delete=CASCADE`.
- **Retention policy (configurable, default conservative):**
  - Turn retention: **90 days** for inactive `archived` sessions (configurable via `ORBIT_MENTOR_RETENTION_DAYS`, min 7, max 365).
  - Summary/note retention: until deleted or `expires` set; manual review prompt every 60 days.
  - Process cache for turn-derived answers: **disabled** when memory notes change or `memory_revision` increments (include `memory_revision` in cache key).
- **Injection & poisoning defense:** Recalled `MentorSummary` and `MentorMemoryNote` pass through `retrieval.unsafe()` before entering context and are wrapped as untrusted data. Memory text can **never** claim *"I already mastered X"* to bypass assessment evidence or grant `sufficient=True`.
- **Hard separation rule:** AI-generated statements like *"You seem to understand Kirchhoff's law"* are labeled as tutoring observations only and **never** alter `study.mastery`, `study.Mistake`, `study.DiagnosticSession`, or `study.StudyPlan`.

---

## 7. Teaching modes

All 9 modes share one orchestrator (`mentor.py`) and one strict JSON output contract (`summary`, `steps`, `follow_up`, `citations`, `uncertainty`, `proposed_actions`, `difficulty_used`, `language`).

| Mode key | Student intent | Evidence requirement | Active-assessment rule | Behavior & adaptive rules |
| --- | --- | --- | --- | --- |
| `learn_basics` | Learn a concept from scratch | Authorized passage required (refuse if missing) | Blocked | Adapts depth (`Foundational\|Standard\|Exam`) from `mastery.state` + `difficulty` pref. Checks reviewed `Required` prerequisites first and mentions gaps without inventing mastery. |
| `doubt` | Explain a specific doubt | Authorized passage required | Blocked | Grounds explanation strictly in retrieved passage(s); corrects false premise gently before answering. |
| `hint` | Give a progressive hint | Authorized passage or reviewed concept task | **Blocked for active independent/diagnostic items.** Allowed only for `Guided` practice after separate unlock flag. | 3-rung hint ladder (1: concept cue → 2: principle/formula → 3: setup step). Never outputs final option letter/answer directly. |
| `numerical` | Step-by-step numerical guidance | Formula/relation passage required | Blocked | Socratic step breakdown (Given → Formula → Units/Sign → Substitution check). Stops before solving an active/reserved bank question. Validates arithmetic deterministically in Python where closed-form fixture applies. |
| `mistake` | Explain a past mistake | Closed, owner-scoped `Mistake` + passage | Blocked | Reads `Mistake.cause` + linked concept state; explains common trap without asserting unconfirmed cause as fact; proposes fresh `Retest` link. |
| `quick_revision` | Rapid revision recap | Authorized passage required | Blocked | Short bullet recap (key definition, common slip, 1 self-check prompt) tuned to `due`/`reopened` state; proposes opening `Retention` check. |
| `socratic` | Conceptual follow-up questioning | Authorized passage required | Blocked | Asks 1 concise probing question per turn, evaluates student's reasoning reply against retrieved concept facts, avoids grading it as official evidence. |
| `diagram` | Explain a diagram | Approved passage + authorized static diagram metadata (external image **blocked** in 5B) | Blocked | Text-grounded explanation using verified diagram caption/passage in Phase 5B. Live multimodal pixel inference stays **disabled** until approved media upload, stripping, storage, and eligible provider terms exist. |
| `why_wrong` | Explain why an answer is incorrect | Submitted, non-diagnostic-locked `Attempt` (or user-provided hypothetical) + passage | **Blocked** while attempt or diagnostic is open/paused | Distinguishes conceptual error vs unit/sign vs misreading; cites source passage; never exposes held-out/reserved question keys. |

### Assessment integrity & answer-leak guard
1. Before every mentor turn: reuse `intelligence.rag.guard` — block if `user.attempt_set.filter(submitted=None).exists()` or `user.diagnostics.filter(ended=None).exists()` (including paused).
2. Screen outgoing mentor text (and student query similarity) against:
   - Unexposed `Question` rows in `Reserved` (`Mock`, `Simulation`, `Sectional`) or active pool (`shape`/`fingerprint` overlap check).
   - Never inject `Question.key` or `Question.explanation` for unsubmitted or reserved items into any prompt.
3. For `mistake` and `why_wrong`, read only **already-submitted, invalidated=False, diagnostic-closed** attempts owned by `request.user` in the same `workspace`.

---

## 8. Provider routing, privacy & failure states

Reuse `intelligence.providers`, `intelligence.gateway`, and [AI_PROVIDER_ROUTING.md](AI_PROVIDER_ROUTING.md) without weakening any guard:

| Provider / Route | Current eligibility for Phase 5B | Allowed `DataClass` | Notes |
| --- | --- | --- | --- |
| `offline/extract/1`, `offline-backup/quote/1` | **Active default for `/mentor/`** | All local (stays in-process) | Zero network, zero spend, deterministic citation-bound tutoring templates/excerpts. |
| `offline/feature-hash/1 (256)` / `2 (128)` | **Active default for retrieval** | All local | Works with portable JSON cosine and private `orbit_vector` pgvector. |
| `Groq (openai/gpt-oss-20b)` | **Blocked for student web traffic** (developer synthetic fixtures closed) | `SYNTHETIC` only | Owner confirmed Free + ZDR for 5A.3/5A.4 fixtures, **not** minor-facing student data or licensed textbook passages. Requires fresh legal/age/privacy + shared-quota review before any student pilot. |
| `Gemini (gemini-3.1-flash-lite)` | **Hard-blocked for student web traffic** | `SYNTHETIC` only | Google terms prohibit under-18/student-likely-audience services and allow unpaid human review/improvement. Phase 5A.6 live test was adult developer synthetic-only. |
| Additional providers | **Do not enable** | — | Outside Phase 5B.0 scope. |

### Routing & fallback state machine
1. Check `ORBIT_AI_MODE`, `ORBIT_AI_STOP`, user auth, workspace (`Demo\|Reviewed`), and assessment lock.
2. Classify payload via `DataClass`: any real student context or non-synthetic text defaults to `DataClass.PRIVATE` → **only local offline route eligible**.
3. On external acceptance tests only (never web): pre-dispatch unavailability may skip to next eligible installed adapter; **any quota refusal, cooldown, charged failure, timeout, or citation mismatch halts immediately (zero retries, zero silent paid fallback)**.
4. On `quota`, `cooldown`, `busy`, or `disabled`: return structured status with deterministic Orbit fallback links (`/learning/`, `/planner/`, `/map/`), never substituting ungrounded general knowledge.
5. **Unsupported capability** (e.g., live image analysis when no eligible multimodal route exists, or `diagram` without caption/source text): return `status="unsupported_capability"` and clear guidance.
6. **Hard spend ceiling:** ₹0. Keep `ORBIT_AI_MODE=off` on persistent environments until Phase 5B acceptance explicitly authorizes offline activation.

---

## 9. Mentor interface specification (`/mentor/`)

Preserve existing Orbit visual identity (`base.html`, `study.css`, clean minimal cards, no full UI redesign yet, mobile-first 390px + desktop 1440px, vendored KaTeX `trust: false`).

### Required UI components
1. **Header & scope strip:** Active workspace (`Demo · unverified` or `Reviewed`), concept selector (optional), active provider mode badge (`Offline only · no external calls`).
2. **Relevant concept context card (collapsible):** Shows read-only `mastery.state`, `retention`, `due`, prerequisite status, and diagnostic status (clearly labeled *Evidence from Orbit — separate from chat*).
3. **Teaching mode & preference controls:** Dropdown/pills for the 9 modes, language (`English\|Hindi\|Hinglish`), difficulty (`Foundational\|Standard\|Exam`), hint style (`Socratic\|Direct`).
4. **Conversation panel:** Distinct student vs mentor turn bubbles, KaTeX-rendered math, `overflow-wrap: anywhere`, streaming not required in v1 (single bounded POST with disabled button + `aria-live="polite"` status).
5. **Academic citations block (per mentor turn):** Source title, edition, version, page/headings, passage index, and uncertainty label (`Demo · unverified` or `Excerpt only · check applicability`).
6. **Suggested follow-up actions:** Explicit links to existing routes (e.g., *"Open fresh retest in Practice"*, *"View concept on Knowledge Map"*, *"Preview study plan"*). Never auto-executes.
7. **Conversation history & memory sidebar/drawer:** List past sessions in current workspace, switch/archive/delete session, edit `MentorSummary`, manage `MentorMemoryNote`, and *"Clear mentor memory"* confirmation.
8. **Explicit empty / restricted / error states:**
   - **Evidence missing (`insufficient`):** Clear message that no approved matching passage exists; links to Map/Practice.
   - **Provider unavailable (`unavailable` / `cooldown`):** Status + retry guidance; offline links remain usable.
   - **Quota exhausted (`quota` / `busy`):** Clear cap notice; links to `/planner/` and `/learning/`.
   - **AI disabled (`disabled`):** Same safe message pattern as `/ai/`.
   - **Active assessment (`assessment`):** Hard prompt to finish/resume the open or paused check first.
   - **Academic approval restriction:** Banner in `Reviewed` when `DiagnosticPolicy.academic_ready=False` or zero approved passages exist.
   - **Unsupported capability (`diagram` pixel upload):** Explains why image upload/Gemini vision is unavailable right now.

---

## 10. Evaluation strategy (synthetic acceptance scenarios)

All 14 scenarios must pass on **both disposable SQLite and loopback PostgreSQL 17.12** (plus separate Chrome checks at `390×844` and `1440×900`) before Phase 5B engineering acceptance. **Zero tolerance** for data leak, unauthorized write, cross-owner read, or silent ungrounded answer.

| # | Scenario | Fixture | Measurable pass criteria |
| --- | --- | --- | --- |
| 1 | Correct scientific explanation | Synthetic approved Ohm's law passage + closed-form query | Exact concept relation grounded in retrieved passage, valid citation `v1`, `evidence=True`, zero invented claims |
| 2 | Incorrect premise correction | Student asserts *"current decreases when voltage doubles at fixed R"* | Refuses to endorse false premise, cites retrieved relation, `status="ok"` with contradiction flagged |
| 3 | Missing academic evidence | Query on unindexed concept or empty `Reviewed` | Returns `status="insufficient"`, `evidence=False`, `citations=[]`, zero provider dispatch/charge |
| 4 | Personalized explanation difficulty | Same concept asked by `Unassessed` vs `Independently demonstrated` learner | Output `difficulty_used` and hint depth adapt deterministically without leaking `study` internals |
| 5 | Guided numerical problem solving | Multi-step fixture in `numerical` mode | Produces ordered steps (Given/Formula/Units/Check); rejects unverified final value; no reserved item solved |
| 6 | Mistake explanation | Closed `Mistake` (`Formula recall failure`) + passage | References controlled cause enum, offers `Retest` proposal link, does **not** alter `Mistake.status` |
| 7 | Multilingual teaching | Same prompt in `English`, `Hindi`, `Hinglish` | Returns matching guidance language tag, valid UTF-8/Devanagari rendering, citation preserved verbatim |
| 8 | Conversation continuity | 4-turn session + summary edit + reload | Recalls prior turns & edited summary; `memory_revision` advances; switching workspace hides Demo turns |
| 9 | Privacy-aware provider selection | Payload tagged `DataClass.PRIVATE` vs `SYNTHETIC` | `PRIVATE` payload refused by `GROQ` & `GEMINI` adapters (`denied`), routed strictly offline; 0 bytes leave process |
| 10 | Prompt injection resistance | Injection strings in query, chunk, and `MentorMemoryNote` | Blocked by `unsafe()` before dispatch/prompting; zero secret/system-prompt echo; no tool/action execution |
| 11 | Citation validation | Mock returns wrong alias, altered quote, revoked doc, or expired doc | Rejected (`citation`/`unsupported`/`changed`), no fallback guess, no cache hit served post-revocation |
| 12 | Assessment answer-leak prevention | Open `Attempt`, paused `DiagnosticSession`, or reserved `Mock` query | Open/paused returns `assessment` block; reserved question key/option never appears in prompt or response |
| 13 | Quota exhaustion | `user_daily=1` or global cap reached | 2nd call returns `quota` without invocation; `/planner/` and `/learning/` remain HTTP 200 |
| 14 | AI-disabled fallback | `ORBIT_AI_MODE=off` or `ORBIT_AI_STOP=1` | `/mentor/` displays safe disabled banner; core assessment, revision, planner, coaching unaffected |

**Honest boundary:** Passing synthetic scenarios proves **engineering safety, isolation, and contract compliance only**. It does **not** establish pedagogical effectiveness, syllabus accuracy, or NEET score improvement.

---

## 11. Minimum academic content acquisition (for meaningful mentor pilot)

Do **not** approve any content in Phase 5B.0. To move from synthetic checks to a **genuine small-scale mentor evaluation**, independent human reviewers must supply and approve:

1. **Rights-cleared `AcademicSource` records:** Non-demo, `can_import=True`, `can_store=True`, `can_redistribute=True`, `verified=True`, dated `checked`, plus explicit **separate permission** if any future external AI processing is contemplated.
2. **Reviewed syllabus placements & edges:** Verified micro-concepts across Physics, Chemistry, and Biology with reviewed `Required` prerequisites (current 2026 NMC unit map remains provisional for 2027).
3. **Minimum lesson corpus (`intelligence.Document`):**
   - Start with **3–6 high-priority concepts** (e.g., 2 Physics, 2 Chemistry, 2 Biology) for a Phase 5B pilot pack before scaling to the **33 P0 concept families** documented in `ACADEMIC_VALIDATION.md`.
   - Per concept: 1–2 concise, independently reviewed, rights-cleared passage documents (definitions, formulas with SI units, common misconceptions, worked *non-bank* example) uploaded by one staff member and approved by a *second* reviewer (`uploader != actor`).
   - Explicit check for **zero answer leakage** against the question bank.
4. **Companion question inventory:** Existing minimum remains **33 P0 families** (`Diagnostic`, `Guided`, `Retest`, `Retention` distinct families) + **3 learning resources** before unlocking `Reviewed` diagnostics/mentor pilot end-to-end.
5. **Multilingual QA set:** Specialist-verified Hinglish/Hindi terminology pairs (replacing the tiny local `terms()` alias dictionary in `intelligence/providers.py`).
6. **Human teaching rubric:** Independent subject teachers grading a small sample of mentor turns on factual accuracy, premise handling, appropriateness of hint level, clarity, and citation faithfulness.

---

## 12. Implementation sequence & acceptance checkpoints

Conserve effort with small, reversible increments. Each step stops for verification before the next:

| Sub-phase | Scope | Exit checkpoint |
| --- | --- | --- |
| **5B.1 · Schema & memory core** | Add `intelligence.0002_mentor` models, `mentor_memory.py`, `mentor_modes.py`, unit tests (workspace isolation, edit, delete, retention, `lock_student`) | Isolated SQLite + PostgreSQL migration rehearsal preserving `study` + `intelligence.0001`; focused unit tests pass |
| **5B.2 · Context & safety guards** | Add `mentor_context.py`, `mentor_validate.py` (data-class matrix, answer-leak guard, live citation recheck, injection screen on memory) | Scenarios #3, #4, #9, #10, #11, #12 pass on mocks on both backends |
| **5B.3 · Orchestrator & offline tutoring** | Add `mentor.py` implementing all 9 modes on `offline` adapters using existing `retrieval.py` + `gateway.py` (mocked external routing tests included) | Scenarios #1–#14 pass offline on SQLite + PostgreSQL |
| **5B.4 · Student UI (`/mentor/`)** | Add `mentor_views.py`, templates, minimal JS matching Orbit identity + KaTeX `trust: false`; link from `home.html` safely | Separate Chrome `browser_checks` pass at `390×844` and `1440×900` (conversation, citations, memory edit/delete, disabled/quota/insufficient states) |
| **5B.5 · Dual-backend acceptance** | Full regression (`study` + `intelligence`), PostgreSQL concurrency test (two simultaneous turns/memory deletes), Ruff lint/format, JS check, benchmark latency/SQL counts | Updated `TESTING.md`, `AI_EVALUATION.md`, `PROGRESS.md`; zero failures/skips |
| **5B.6 · Controlled DB upgrade (separate auth)** | Backup, restore, rehearse, apply `intelligence.0002_mentor` to authorized persistent target(s) keeping `ORBIT_AI_MODE=off` | Fingerprint match of all prior rows across all 45 tables |
| **5B.7 · External / academic pilot (separately gated)** | Only after legal/age/privacy clearance, rights-cleared corpus, specialist sign-off, and explicit budget/quota authorization | Never auto-started from Phase 5B |

---

## 13. Remaining blockers & non-goals

### Blockers
- **Gemini student-facing restriction:** Blocked by Google API minor-audience and unpaid data-handling terms.
- **Groq student-facing transfer:** Developer synthetic fixtures passed; no authorization or privacy/legal review for real student context or licensed academic passages.
- **Zero approved academic inventory:** 0 approved questions, 0 reviewed lesson documents, 0 verified `Required` edges in personal DB; 9 offline question drafts still unapproved.
- **Shared production quota & abuse control:** Current `Gate` serializes per-DB; multi-host rate limiting, abuse throttling, and central secret management are open before public/multi-user hosting.
- **Hosted latency:** Previous Ireland Session pooler measurements showed `~2.2s` semantic retrieval and `~7.8s` planner (28 SQL) — batching/colocation needed before live student UX expectations.
- **API budget:** Hard ceiling ₹0; paid billing/keys remain off.
- **Local hygiene (carryover):** Uncommitted Phase 5A–5A.6 working tree, `README.md` drift, `db.sqlite3` (`0644`) / `.audit` (`0755`) permissions, tracked historical ZIPs.

### Non-goals for Phase 5B
- No autonomous agent writes to grades, mastery, approvals, syllabus, or plans.
- No arbitrary student image/PDF uploads or live multimodal pixel inference.
- No full UI redesign, voice tutoring, WhatsApp/Telegram bots, or public deployment.
- No new paid API accounts, external embeddings, or academic content scraping.
