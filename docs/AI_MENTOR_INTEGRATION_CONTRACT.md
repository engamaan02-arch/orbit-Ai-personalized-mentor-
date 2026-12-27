# Future mentor boundary · design only

Phase 5B has not started. The external acceptance batch is exhausted. Do not connect the student interface to the synthetic transport.

## Available operations

* Resolve the authenticated active user from Django and workspace from the session. Require Demo or Reviewed, reject Independent, and check unfinished attempts and diagnostics before retrieval and display. Never take an owner identifier from a prompt.
* Call intelligence.rag.answer(user, workspace, query, purpose, language) with a short learning question, an allowed purpose and English, Hindi or Hinglish. Only the offline path is available to the web. Respect the disabled and budget states. No key, system prompt, raw student history or hidden solution may enter frontend code.
* The current success record includes status, evidence flag, verbatim answer, concept, uncertainty, source metadata, guidance and model identity. Source citations must be rebuilt from live permitted chunks. A refusal has a normalized status, evidence false and an empty citation list. Show explicit missing evidence, disabled, quota and unavailable states without silently generating general knowledge.
* The local context builder reads minimal concept sufficiency, retention and corrective state, or a plan generation and reported commitments. Treat coaching reports as reports. Reuse [existing service boundaries](AI_INTEGRATION_CONTRACT.md). These are internal inputs only. The smoke adapter never accepts student messages.
* The mentor may propose actions for user review. Only existing deterministic services can mutate study plans, attempts, grades, evidence, approval, revision and coaching records under their normal permissions. Candidate questions remain outside the published bank pending independent specialist review.

## Gates before new engineering or use

Require new user direction. Resolve live scientific response validation, citation failures and complete usage accounting on separately authorized fixtures. Require age and privacy review, lawful processing rights, provider controls and a shared durable zero-cost quota system before any external student use. A runtime adapter would need abuse controls, deduplicated request IDs, server-side secret management, cross-worker reservations, language and subject evaluations, safe refusal and permission revocation tests. Never expand a test credential into a production route.

For hosting, separately verify worker memory, CPU, sleep and restart behavior, database latency, TLS, egress policy, static files and private backup recovery with the Mac offline. Keep Postgres roles isolated and Data API disabled. Do not treat free-plan availability as an uptime or privacy guarantee.

## Phase 5A.4 reliability boundary

Historical live acceptance remains 3/5. Basic text, JSON and one Hinglish quote passed. An English grounded reply and science response were rejected. Only the failing checks are recoverable. Offline tests exercise the revised contracts. A future consumer must distinguish provider success from application acceptance, handle unknown or partial usage, and surface failure without reconstructing an answer. Never retry a rejected citation or replace unavailable evidence with a model guess. The science grammar is fixture-specific. Exact copied text can establish quotation fidelity only.

Require the [two-case retest](AI_EVALUATION.md#proposed-live-retest--authorization-required), complete per-attempt accounting and explicit project-owner direction before Phase 5B. All separate student privacy and academic gates above remain in force.

## Phase 5A.5 · multi-provider boundary

Use the existing provider-independent gateway and RAG services. The new Gemini candidate supports text and structured synthetic fixtures through injected mocked transport. Profile information records potential multimedia inputs and context capacity, but neither media nor remote embeddings can be invoked. A server-side request classification is required for new external adapters. Groq is first among eligible installed synthetic candidates. Pre-dispatch unavailability may select another eligible adapter. Once a remote attempt or quota refusal occurs, the request ends. Real student records remain local and deterministic. The Google age and audience terms prevent Gemini use in a service likely to be accessed by minors. [Routing contract](AI_PROVIDER_ROUTING.md) and [provider review](AI_PROVIDER_SETUP.md). Phase 5B has not begun.

## Phase 5A.6 verified developer fixture behavior

Gemini completed four live synthetic calls, covering authentication/text, JSON, validated citation and a simple generated image. This does not establish student-submitted image support, broad visual understanding or private data eligibility. The Google audience restriction remains a deployment blocker. Existing deterministic services and local embeddings remain authoritative. There is no remaining external allowance and Phase 5B has not begun.

## Phase 5B.0 · blueprint & contract update (28 December 2026)

Design only — see [PHASE_5B_IMPLEMENTATION_PLAN.md](PHASE_5B_IMPLEMENTATION_PLAN.md). No Phase 5B code, migration, provider change or external call is authorized yet.

- **Layering:** Add mentor orchestration inside `intelligence/` (`mentor_modes.py`, `mentor_context.py`, `mentor_memory.py`, `mentor_validate.py`, `mentor.py`, `mentor_views.py`) over existing `study` read APIs and `intelligence` RAG/gateway services. No duplicate learning engines.
- **Memory vs evidence:** Proposed `MentorSession`, `MentorTurn`, `MentorSummary`, `MentorMemoryNote`, `MentorPreference`, and `MentorFeedback` (`intelligence.0002_mentor`) store conversation/preference state only. AI conclusions never mutate `study.Attempt`, `study.Mistake`, `study.mastery`, `study.DiagnosticSession`, `study.StudyPlan`, or academic approvals.
- **Data classification:** Student context, mistakes, plans, coaching reports, and memory notes default to `DataClass.PRIVATE` (offline-only). Existing external profiles (`GROQ`, `GEMINI`) accept `DataClass.SYNTHETIC` only, so real student context fails closed at `intelligence.gateway.dispatch`.
- **Teaching modes:** 9 structured modes (`learn_basics`, `doubt`, `hint`, `numerical`, `mistake`, `quick_revision`, `socratic`, `diagram`, `why_wrong`). Active/paused assessments and reserved items block hints and answers; `diagram` stays text-grounded only until multimedia upload security and eligible provider terms exist.
- **Actions & fallbacks:** Mentor may emit link-only proposals to existing transactional `study` endpoints. On `disabled`, `insufficient`, `quota`, `busy`, `cooldown`, `unavailable`, or `assessment`, return safe deterministic states without fabricating general knowledge.
- **Academic & provider gates:** ₹0 budget, Gemini student-facing activation blocked, Groq student-data transfer unapproved, and reviewed academic corpus still empty. Implementation starts only under separate direction beginning at Phase 5B.1.

## Phase 5B.1–5B.5 · implemented offline boundary (28 December 2026)

Implemented in `intelligence/` (`0002_mentor`, `mentor_modes.py`, `mentor_memory.py`, `mentor_context.py`, `mentor_validate.py`, `mentor.py`, `mentor_views.py`, `admin.py`, `mentor.html`, `mentor.{css,js}`). Accepted offline (`582/582` across SQLite + PostgreSQL 17.12 + native `pgvector 0.8.2` + Chrome; see [MENTOR_EVALUATION.md](MENTOR_EVALUATION.md)). Persistent SQLite and Supabase dev remain untouched at 30 migrations pending separate **5B.6** authorization. Student-facing external AI and academic pilot remain blocked.
