# Feature tracker
Statuses apply to the complete requirement. See TESTING.md for the subset exercised.

|ID|Scope|Status|Current boundary|
|---|---|---|---|
|F01|Private login, session, profile|Tested|Local account and basic profile|
|F02|Exam configuration, syllabus hierarchy, prerequisites|In progress|Versioned 2026 unit map, internal topic groups, candidate prerequisites and comparison. Official 2027 verification pending|
|F03|Three-stage diagnostic|Tested|Resumable baseline, investigation and confirmation using isolated fixtures. Academic acceptance pending|
|F04|Baseline, goals and deadline|In progress|Target and external scores|
|F05|Daily and weekly planning|In progress|Date-specific capacity, reset and next action|
|F06|Workspace and YouTube|Not started|Needs approved resources|
|F07|Timed assessment runner|In progress|Autosave, shuffle, retry, conflict handling and diagnostic time budgets. Full timed exam pending|
|F08|Adaptive selection and independent mocks|In progress|Workspace isolation, approved pools, family exclusions and reservation tested. Full mock assembly pending|
|F09|Mistake bank and corrective work|In progress|Issue-specific history, recurrence and delayed outcomes tested|
|F10|Knowledge profile and revision|In progress|Knowledge Map, independent and guided counts, open issues and due queue|
|F11|Grounded mentor|Not started|Offline|
|F12|History, backup and export|In progress|Attempt history, SQLite backup and JSON|
|F13|Constraints and recovery|In progress|Persistent daily override and reset|
|F14|Generated candidates and validation|In progress|Human review and source gates tested. AI authoring remains offline|
|F15|Exam trends and backtesting|Deferred|Needs authorized papers|
|F16|Resource timestamps|Blocked|No reviewed segments|
|F17|Notes, bookmarks and search|In progress|Mistake notes|
|F18|Strategy and timing|In progress|Confidence and timestamps|
|F19|Automated report ingestion|Deferred|Manual entry only|
|F20|Deep AI tutoring|Deferred|Requires grounded evaluation|
|F21|PW connection|Blocked|Authorization unavailable|
|F22|Expansion|Deferred|Post-pilot|
|A|Confirmed marks lost by cause|Not started|No scoring rules|
|B|Confidence calibration|In progress|Capture and prioritization|
|C|Forgetting patterns|In progress|Configurable delays|
|D|Explain It Back|Not started|Text first|
|E|Prerequisite checks|In progress|Reviewed direct dependency checks tested with synthetic inventory. Academic review pending|
|F|Coaching synchronization|Not started|Routine stored as text|
|G|External mocks|In progress|Validated additive totals and dates, partial splits supported|
|H|Full, short and recovery modes|In progress|Time override|
|I|Hint ladder|Not started|Independent checks only|
|J|Subject-specific learning|In progress|Three exercises|
|K|Resource effectiveness|Not started|No resources|
|L|Printable notebook|In progress|Review and editable notes|
|Privacy|Owner access, export and deletion|Tested|Local scope|
|Content|CSV/JSON dry-run, deduplication, review, key corrections|In progress|Phase 3A import, review, coverage and regrading tested on synthetic data. No reviewed academic bank yet|
|Assessment|Chapter, topic, concept, adaptive, weakness, timed subject, mixed, PYQ, custom, coaching, simulation and OMR|In progress|One-item demo, reviewed and independent checks. Full papers pending|
|Study|Calendar, weekly review, timer, diagrams, math, external logs|Not started|Pending|
|Operations|PostgreSQL, HTTPS, jobs, monitoring and acceptance|PostgreSQL verified locally|Hosting and operational acceptance pending|

## Phase 3A engineering acceptance
|Subset|Status|Evidence|
|---|---|---|
|Version, source and provenance schema|Tested|Synthetic migration through 0004 to 0005|
|CSV/JSON preview, dry run, duplicate reports, retry and rollback|Tested|CLI, Django admin and fixtures|
|Review, publication and workspace eligibility|Tested|Permissions, source gate and browser workflow|
|Correction, invalidation and evidence updates|Tested|Historical order, transactional retry, affected and unrelated records|
|KaTeX and chemistry|Tested|Local assets, mobile viewport and escaped preview|
|Admin coverage, search and scale|Tested|Synthetic fixtures through 10,000 versions|
|Real reviewed inventory|Blocked|Needs permitted materials and human validation|
|Personal database upgrade|Tested|Phase 3A.1 verified restore, rehearsal, 0004 to 0005, record preservation and routes|

## Phase 3B

|Subset|Status|Evidence|
|---|---|---|
|Versioning, imports and graph|Tested|Draft preview, explicit reuse, comparison, acyclic hard edges and traversal|
|Map and concept detail|Tested|Desktop client, mobile Chrome, evidence and inventory filters|
|2026 unit mapping|In progress|50 source unit locators matched. Topic-level review pending|
|Reviewed prerequisite links|Blocked|14 proposals, no independent validation|
|Official 2027 syllabus|Blocked|No applicable document verified|
|Personal 0006 upgrade|Tested|Phase 3B.1 restore, rehearsal and local migration verified|
|Review notes and dispute filtering|Tested|Django admin History, staff evidence and candidate dispute checks|
|Academic pilot|Blocked|No approved questions or resources. See ACADEMIC_VALIDATION.md|

## Phase 3C

|Capability|Status|Evidence and boundary|
|---|---|---|
|Preparation inputs and editable confidence|Tested|Self-report affects priority only|
|Three-stage diagnostic and pause/resume|Tested|Synthetic reviewed cases and separate Chrome Demo runs|
|Adaptive rank, family exclusions and reviewed probes|Tested|Direct prerequisites only, maximum one hop|
|Evidence, snapshots, correction replay and map|Tested|Live effective grades and preserved history|
|Staff policy, inventory and selection logs|Tested|Academic gate off by default|
|First three-subject inventory|Blocked|Nine AI drafts awaiting rights and academic review|
|Personal 0007 and 0008 upgrade|Tested|Backup, restore, rehearsal and all old fields verified on 27 December|
|Bounded clock and paused practice|Tested|Shared clock, saved item, conflict guard, hidden feedback|
|Reviewer packet|Prepared|Nine drafts awaiting specialist decisions|
|Advanced mastery and retention|Engineering tested|Phase 3D isolated acceptance below|

## Phase 3D

|Capability|Status|Boundary|
|---|---|---|
|Concept evidence, versioned policy and history|Engineering tested|Eligible attempts, retrospective rules, grade changes and invalidation|
|Retention and revision|Engineering tested|Independent single checks, active and blocked queue, configurable intervals and horizon|
|Learning profile and Knowledge Map|Engineering tested|Workspace-specific evidence and distinct concept denominators|
|Personal upgrade|Verified|3D.1 restored, rehearsed and applied 0009. Prior values preserved.|
|Revision recovery and clock boundaries|Tested|Explicit end, chronological replay, elapsed UTC delay and evidence threshold|
|Planner inputs|Documented|PLANNER_INTEGRATION_CONTRACT.md. Phase 4A has not started.|
|Academic use|Blocked|33 P0 families and three resources still needed|
|Educational effectiveness|Unknown|Synthetic scenarios only|

## Phase 4A · isolated engineering acceptance

|Capability|Status|Scope|
|---|---|---|
|Adaptive daily planning and roadmap|Passed|Configurable capacity, commitments, sessions, breaks, reviewed dependencies and explainable priority|
|Replanning, backlog and task execution|Passed|Versioned preview, protected work, dated exceptions, history, existing quiz and live eligibility|
|Policy administration and planner contract|Passed|Validated append-only versions and [service contract](PLANNER_INTEGRATION_CONTRACT.md)|
|Regression and migration rehearsal|Passed|147 Django and eight Chrome, restored synthetic SQLite and demo copy|
|Personal upgrade|Verified|Phase 4A.1 reached 0010 with 32 earlier tables preserved. 151 Django and eight Chrome tests passed. Coaching contract documented only.|
|Academic pilot|Blocked|Zero approved questions and reviewed learning links. No educational effectiveness claim|
|Local coaching synchronization|Engineering tested in Phase 4B|Manual and JSON import, mapping review, reported progress, homework and unified planning. Personal upgrade verified through 0011. 172 Django and nine Chrome passed.|
|External provider connections and runtime AI|Unstarted|Contracts only|

## Revised sequence after 4B.1

|Phase|Status|Gate|
|---|---|---|
|4C.0 Architecture audit|Documentation complete|[Compatibility findings](POSTGRESQL_COMPATIBILITY_AUDIT.md)|
|4C PostgreSQL and Supabase Foundation|Offline acceptance passed|[179 Django and 9 Chrome on each engine, 9 PostgreSQL extras](TESTING.md). [Hosted results in 4C.1](SUPABASE_SETUP.md)|
|4C.1 PostgreSQL Security, Compatibility and Migration Acceptance|Development acceptance passed|184 Django and 9 Chrome per backend plus 10 PostgreSQL extras. Private schema, roles, verified TLS and synthetic restore checked. [Limits](KNOWN_ISSUES.md)|
|5A AI integration|Offline foundation accepted on disposable databases|[446 checks](TESTING.md). No external provider or native pgvector acceptance. Real academic use remains blocked|
|5A.1 Controlled acceptance|Persistent migrations and native exact-search acceptance passed|[447 local test executions](TESTING.md), separate hosted rollback probes. No eligible external route. [Handoff](PHASE_5A_HANDOFF.md)|
|5A.2 Provider preparation|Offline checks and secure placeholders complete|[External activation blocked](AI_PROVIDER_SETUP.md) pending eligibility, adapter and explicit authorization|
|5A.3 Groq synthetic integration|Partial live acceptance, budget exhausted|468 local passes, 3/5 live validations passed, ₹0 owner-confirmed. [Report](AI_EVALUATION.md). No student activation or Phase 5B|

## Phase 5A.4 · offline acceptance

- Implemented usage capture before response validation, partial usage handling, idempotent finalization, distinct refusal categories and stricter science and citation contracts.
- Verified 505 local executions on SQLite, PostgreSQL, native pgvector and Chrome with synthetic transport. No fresh provider usage.
- Pending explicit authorization and two targeted live passes. Phase 5B and academic use remain blocked. [Evidence and retest](AI_EVALUATION.md#proposed-live-retest--authorization-required).
## Phase 5A.4 targeted live acceptance

The owner authorized two synthetic Groq calls. Both science and English RAG passed live validation with 297 provider reported input and 97 completion tokens total. The earlier failed results remain historical. No further live allowance exists. Phase 5B and academic use remain blocked.

## Phase 5A.5 offline multi-provider foundation

Gemini Flash-Lite candidate, shared quota counting, deterministic routing, data classification, REST adapter, response accounting, exact RAG citations and multimodal integration contract are implemented. Full isolated acceptance recorded 533/533 passing executions. Final focused intelligence suite passed 65/65 on SQLite and 65/65 on PostgreSQL after thought signature handling was added. These runs overlap the full suite. Live Gemini transport remains disabled. Free account, age and privacy eligibility and exact project quotas must be verified before isolated adult developer smoke approval. Google audience terms block the student-facing application. No Phase 5B.

## Phase 5A.6 preparation

Offline credential loading passed on the existing private file. Proposed live acceptance includes authentication plus text, structured JSON, native grounded RAG and a conditional synthetic image. Await separate explicit authorization. Live Gemini remains disabled.

## Phase 5A.6 live fixture acceptance

Gemini authentication, text, structured JSON, native grounded RAG and fixed synthetic image understanding passed live (4/4 requests). Local affected suites passed 68 each and native suite 3. The original Groq acceptance remains preserved. The external allowance is consumed. Student-facing Gemini, academic approval and Phase 5B remain gated.

## Phase 5B.0 · mentor architecture blueprint

Documentation only. Added [PHASE_5B_IMPLEMENTATION_PLAN.md](PHASE_5B_IMPLEMENTATION_PLAN.md) and updated [AI_MENTOR_INTEGRATION_CONTRACT.md](AI_MENTOR_INTEGRATION_CONTRACT.md). No Phase 5B code, migration, provider activation, database change or external call. Academic and student-facing provider gates remain closed.

## Phase 5B.1–5B.5 · offline AI Mentor acceptance

|Capability|Status|Boundary|
|---|---|---|
|Schema & memory (`intelligence.0002_mentor`)|Engineering tested|6 additive models, disposable SQLite & PG rehearsals only; persistent DBs untouched|
|Context intelligence & privacy guards|Engineering tested|`DataClass.PRIVATE` fails closed externally; zero PII/free text in `external_safe`|
|9 teaching modes & adaptive strategy|Engineering tested|Offline source-grounded composition; `diagram` text/caption only|
|`/mentor/` UI & Chrome acceptance|Engineering tested|`390×844` and `1440×900` Chrome; KaTeX `trust: false`; no full UI redesign|
|Regression acceptance|Passed|`582/582` across SQLite + PostgreSQL 17.12 + native `pgvector` + Chrome; zero skips|
|5B.6 persistent upgrade & acceptance|Passed (both targets)|`db.sqlite3` & Supabase dev upgraded `30 → 31` (`intelligence.0002_mentor`), `42/42` data tables matched, `orbit_runtime` minimal DML, `pgvector 0.8.2` verified, `ORBIT_AI_MODE=off`. See [record](PHASE_5B6_MIGRATION_ACCEPTANCE.md)|
|5B.7 external/academic pilot|Blocked|Requires provider legal clearance, ₹0/budget policy, and reviewed academic corpus|
|5C Question Intelligence (offline)|Engineering accepted|3 additive models (`0003_question_intelligence`), 9 strategies, Physics/Chem/Bio screening, family dedup, pending-only `study.imports` handoff, `/qi/` staff UI, `608/608` dual-backend passes|
|5C.1 QI persistent upgrade & acceptance|Passed (both targets)|`db.sqlite3` (`0600`) & Supabase dev upgraded `31 → 32` (`54` tables), `48/48` data tables matched, minimal `orbit_runtime` DML, `pgvector 0.8.2` verified, `ORBIT_AI_MODE=off`. See [record](PHASE_5C1_MIGRATION_ACCEPTANCE.md)|
|5D NEET content population plan|Blueprint complete|[PHASE_5D_CONTENT_POPULATION_PLAN.md](PHASE_5D_CONTENT_POPULATION_PLAN.md). Zero real content ingested/approved; Phase 6 unstarted|
|5D.1 Syllabus verification & staging|Staging & rehearsals passed|NEET 2027 unpublished (`nmc-2026-map2` provisional); NCERT ingestion blocked; `.audit/content-staging/` (`0700`) + SQLite/PG rehearsals passed; 9 pilot drafts previewed; persistent DBs untouched. See [PHASE_5D1_HANDOFF.md](PHASE_5D1_HANDOFF.md)|

## Phase 5D.2 · Actual Knowledge Base Population

|Capability|Status|Boundary|
|---|---|---|
|Personal provisional 2026 syllabus|`Imported draft`|`nmc-2026-map2` (`265` concepts, `14` candidate edges, `0` reviewed, idempotent)|
|OpenStax 2e license audit & reference|`Verified (AI-excluded)`|`CC BY-NC-SA 4.0` + AI/LLM clause; `3` prefaces & `3` chapters quarantined locally for human reference only|
|Starter pack + diagnostic + expansion Qs|`Imported Pending`|`78` Pending (`71` distinct families; P0 `35` independent families / `42` Qs); `0` Approved; `24` Demo untouched|
|Original lesson corpus, chunks & local embeddings|`Staged & disposable-RAG tested`|`21` original docs, `94` chunks, `94` local 256-dim embeddings (`₹0`); personal DB has `0` staff accounts|
|Consolidated review packets|`Prepared`|Questions (78), Lessons (21), Edges (14), Hinglish terminology QA (11 terms)|
|Academic approval / Reviewed workspace|`Blocked`|`0` approved items; `0` staff/reviewer accounts in personal DB; `demo-v1` concept version gate on P0 docs|

## Phase 5D.3 · Academic Knowledge Engine & JSON Content Foundation

|Capability|Status|Boundary|
|---|---|---|
|Version-aware `demo-v1` concept provenance|`Tested`|`ohm`/`mole`/`cell` stay `demo-v1`; `Reviewed` requires reviewed `SyllabusNode` placement|
|Canonical JSON Schema (`v1.0`, 11 types)|`Implemented & verified`|`13` checksummed packs round-trip verified (`intelligence/academic_schema.py`)|
|Historical pattern analytics|`Engineering tested`|Deterministic Python; `data_origin='synthetic'` guard; `0` real PYQs ingested|
|Unified AI tool contract (`12` tools)|`Tested`|Read-only, owner-scoped, assessment-guarded (`intelligence/academic_tools.py`)|
|Bilingual & formula retrieval|`Benchmarked`|`36` docs, `124` chunks/embeddings, `9/10` exact top-1 (`10/10` concept), `21.87 ms` avg|
|Interactive staff setup & pending ingest CLI|`Implemented & tested`|Groups configured; `0` interactive staff users created yet|
|Content expansion (`Pending` drafts)|`Imported / Staged`|`123` Pending Qs (`116` fam), `36` lessons, `70/265` objectives covered, `22` formulas, `21` misconceptions, `0` Approved|

## Phase 5D.4 · Large-Scale Expansion & Historical Metadata

|Capability|Status|Boundary|
|---|---|---|
|Staff accounts (`orbit_uploader`/`orbit_reviewer`)|`Verified`|Owner-created, least privilege, `student`/`demo` untouched|
|Personal DB Pending RAG corpus|`Persisted`|`36` docs, `124` chunks, `124` local embeddings (`₹0`, `0` approved)|
|Pending Question Bank (`500+` checkpoint)|`Imported Pending`|`513` Pending (`506` families, `0` dupes, `0` Approved, `24` Demo untouched)|
|Objective coverage|`209 / 265 (78.9%)`|`33` doc+Q substantive, `176` partial, `56` uncovered|
|Formulas / Misconceptions / Concepts|`90` / `65` / `265`|Canonical v1.0 JSON packs verified|
|Historical NEET/AIPMT metadata (`2010–2026`)|`23` sessions verified|`0` papers acquired, `0` answer keys acquired (rights pending)|
|100-query retrieval eval|`Benchmarked`|`92.2%` Top-1, `95.6%` Top-5, `10/10` off-topic rejected, typo `1/3`|
|Dual-backend regression|`Passed`|SQLite `103/103` + PostgreSQL 17.12 `103/103`|

## Phase 5E · Historical NEET Intelligence Engine

|Capability|Status|Boundary|
|---|---|---|
|Verified AIPMT/NEET timeline (`2005–2026`)|`33` sessions|`0` papers, `0` keys acquired (NTA prior permission required)|
|Historical pipeline (keys, dedup, taxonomy, backtest)|`Tested`|Engineering complete; real data `no_data`|
|Staff dashboard (`/historical/`)|`Tested`|`403` student, `200` staff, zero fabricated charts|
|Personal DB Pending RAG corpus|`58` docs|`170` chunks, `170` local embeddings (`₹0`, `0` approved)|
|Substantive objective coverage|`55 / 265`|`154` partial (`doc` or authored Q), `56` stub-only|
|Dual-backend regression|`Passed`|SQLite `108/108` + PostgreSQL 17.12 `108/108`|

## Phase 5E.1 implementation checkpoint

10K private mapping and screening processed all 580 IDs and 10,000 questions. 2,725 generated Guided candidates accepted for disposable rehearsal only, 7,275 quarantined. 25 placeholder replacement drafts created, 31 still need specialist drafting. Correctness fixes and final regression underway. Academic approval and Phase 5F remain gated.

## Phase 5E.2 · Controlled Content Import, Recovery & Expansion

|Capability|Status|Boundary|
|---|---|---|
|Orbit 10K mapping recovery (`orbit10k-map-2`)|`Completed`|`476` High, `94` Medium, `8` Unmapped, `2` Ambiguous; `2,975` eligible P/C Guided (`+250`), `7,025` quarantined (`5,000` Bio)|
|Biology claim-level evidence audit|`Honest 0 recovered`|`5,000` Bio items remain quarantined (zero circular AI evidence)|
|Personal SQLite Pending import|`Persisted & idempotent`|`3,660` Qs (`24` Demo, `3,636` Pending, `0` Approved), `722` Pending families, `114` Pending docs, `338` chunks, `508` embeddings (`170` legacy + `338` `1-alias2/256`)|
|Syllabus coverage (`nmc-2026-map2`)|`111` doc+Q / `154` partial / `0` stub-only|All `265/265` have non-stub authored Pending Q; `56` historical stubs preserved|
|Diverse originals, formulas & misconceptions|`Expanded Pending`|`+36` diverse Qs (`36` new families), `120` formulas (`+30`), `92` misconceptions (`+27`)|
|Staff `/qi/` summary|`Updated`|Reads `phase5e2/reports/summary.json` first (fallback `phase5e1`)|
|Dual-backend focused regression|`Passed`|SQLite `117/117` + PostgreSQL 17.12 `118/118`; Ruff `3/3`; PG stopped|
|Supabase / External AI / Approvals|`Unchanged / Closed`|Supabase untouched, `ORBIT_AI_MODE=off` (`₹0`), `0` Approved, no commits, no Phase 5F|

## Phase 5E.3 · Comprehensive Academic Expansion & Review Readiness

|Capability|Status|Boundary|
|---|---|---|
|Complete Pending syllabus draft docs|`265 / 265`|`+154` EN+Hinglish docs ingested (`268` total Pending, `0` partial/stub-only, **`0` Approved**)|
|Orbit 10K `orbit10k-map-3` recovery|`3,025` eligible|`+50` P (`1,503` P + `1,522` C + `0` B); `6,975` quarantined; `7` KG gap candidates|
|Biology claim-level audit (`25` families)|`250` claims audited|`0` verified citations, `0` recovered, `5,000` quarantined (zero circular AI evidence)|
|Formulas / Misconceptions / Edges / SVGs|`141` / `119` / `32` / `10`|Strict v1.0 sealed JSON packs + accessible XML-valid SVGs (`0700`/`0600`, `pending_review`)|
|Personal DB Pending totals|`3,746` Qs / `759` families|`24` Demo, `3,722` Pending, `0` Approved; `1,416` chunks, `1,586` embeddings (`₹0`)|
|Retrieval scale eval (`1,416` chunks)|`70.0%` Top-1 / `95.0%` Top-5|Pure feature-hash flags need for hybrid/dense upgrade at scale|
|Dual-backend regression|`Passed`|SQLite `117/117` + PG 17.12 `118/118`; Ruff `3/3`; PG stopped|

## Phase 5E.4 · Hybrid RAG, Query Understanding & Review Readiness

|Capability|Status|Boundary|
|---|---|---|
|Silent truncation bug fixes|`Fixed`|`retrieval.py[:512 → 4096]`, `documents.py::scope_docs[:100 → 1000]`|
|Offline query understanding (`query_understanding.py`)|`Tested`|EN/Hindi/Hinglish aliases, protected symbols, intent routing, distance-1 typo expansion|
|Hybrid BM25+vector+formula RAG (`1,416` chunks)|`Accepted offline`|**`97.8%` Top-1**, `98.9%` Top-5, `0.983` MRR, `9/10` off-topic rej, `0` leaks, `1.73 MB` peak|
|`multilingual-e5-small` evaluation|`Deferred`|MIT (~118M); unnecessary while zero-dep hybrid hits `97.8%` Top-1|
|Fresh local server & RBAC|`Verified`|`/historical/` fixed (`403` student / `200` staff); `/qi/` shows `3,025` eligible|
|P0 reviewer packets (`ohm`/`mole`/`cell`)|`Prepared`|`.audit/phase5e4/reviewer_packets/` (`0600`, **`0` approved**)|
|Phase 5F integration contract|`Documented`|[PHASE_5F_INTEGRATION_CONTRACT.md](PHASE_5F_INTEGRATION_CONTRACT.md) (unstarted)|
|Dual-backend regression|`Passed`|SQLite `124/124` + PG 17.12 `125/125`; personal DB & Supabase untouched; `₹0`|

## Phase 5F · Unified Orbit AI Brain (Offline Orchestration)

|Capability|Status|Boundary|
|---|---|---|
|Unified AI Brain (`brain.py`, `/brain/`)|`Accepted offline`|Zero schema migrations, zero external calls (`ORBIT_AI_MODE=off`, `₹0`)|
|Intent classifier (`brain_intents.py`)|`Tested`|`27` deterministic intents (`22` student + `5` guards), EN/Hindi/Hinglish, multi-intent|
|Controlled tool registry (`brain_tools.py`)|`Tested`|`19` allowlisted typed tools, `MAX_TOOLS=6`, `16 KB` cap, fail-closed args|
|Personalized decision engine (`brain_decisions.py`)|`Tested`|`9` paths A–I, read-only profile, state-fingerprinted idempotent proposals|
|Retrieval fixes & 10K BM25 scaling|`Verified`|`SYMBOL_RE` `\b` fix, `10,000` chunks = `96.84 ms` / `20.20 MB`|
|Dual-backend regression|`Passed`|SQLite `129/129` + PG 17.12 `130/130`; personal DB & Supabase untouched|
|Real academic / external AI activation|`Blocked`|`0` approved items, `0` PYQs, reviewer sign-off & legal clearance pending|

## Phase 5G · Personalized AI Teacher & Real Plan Application

|Capability|Status|Boundary|
|---|---|---|
|Real atomic plan application (`confirm_plan_proposal`)|`Tested`|Writes `DailyAvailability` + new `StudyPlan` gen, preserves completed `PlannedWork`, stale & idempotent|
|`16` teacher modes, `4` depths, EN/Hinglish/Hindi|`Tested`|Reuses `mentor_modes.MODES`; adaptive `recommend_depth()`|
|SVG safety validator (`svg_safety.py`)|`Tested`|`10/10` staged SVGs pass; `6/6` XSS/XXE/external URL payloads blocked|
|Responsive `/brain/` UI + `/mentor/` link|`Tested`|Zero duplicate chat apps; no Phase 6 full redesign|
|10 student journeys (`A–J`) + SVG + UI suite|`Passed`|SQLite `134/134` + PG 17.12 `135/135`; `0` migrations; personal DB & Supabase untouched|
|Academic / external AI / Phase 6|`Gated`|`0` approved items, `0` PYQs, `ORBIT_AI_MODE=off`, **INR 0**|

## Phase 6 · Premium UI/UX Redesign & Deployment Prep

|Capability|Status|Boundary|
|---|---|---|
|Midnight + Light design system (`study.css`, `orbit-ui.js`)|`Accepted`|Zero external frameworks/fonts, anti-FOUC, WCAG AA focus/reduced-motion|
|Global shell (`base.html`, sidebar, mobile drawer/bar)|`Accepted`|Inline SVG favicon (no `404`), staff nav isolated|
|Dashboard, Login, Ask Orbit, Mentor, Map, Planner, Review|`Verified`|`60/60` Chrome checks (`5` viewports × `12` pages), `0` console errors, `10` screenshots inspected|
|Journey E (interrupted session continuation)|`Verified`|`turns=2`, `idempotent_retry=True`, `attempts_created=0`|
|Phase 7 deployment contract|`Documented`|[PHASE_7_DEPLOYMENT_CONTRACT.md](PHASE_7_DEPLOYMENT_CONTRACT.md) (not deployed)|
|Dual-backend & JS checks|`Passed`|SQLite `134/134` + PG 17.12 `135/135` + `5/5` JS; personal DB & Supabase untouched; `₹0`|

### Biology batch 1

150 original pending candidates across 19 objectives in private staging. Evidence and screening checkpoint in `.audit/bio1/manifest.json`. Zero approvals.


## Complete Frontend Reconstruction (29 December 2026)

|Capability|Status|Boundary|
|---|---|---|
|Centralized design system & cache-busting (`study.css`, `?v=20261229-ui2`)|`Accepted`|Dark (`#0B101B`) + Light + PCB subject tokens, zero external fonts/frameworks|
|Unified app shell (`base.html`, `orbit-ui.js`)|`Accepted`|`256px` SVG sidebar, workspace pill, mobile drawer + backdrop + bottom nav, zero `innerHTML`|
|AI Tutor / Planner / Revision tab consolidation|`Accepted`|`/brain/` ↔ `/mentor/`, `/planner/` ↔ `/coaching/`, `/review/` ↔ `/learning/`|
|Scoped `bank.css`, `map.css`, `mentor.css`, `qi.css`|`Accepted`|No global `.switch` or light-only style leakage|
|Historical `no_data` contrast & nested `<main>` fix|`Accepted`|Dual-theme `.alert-warn` readable in dark & light|
|Multi-viewport Chromium QA (`ui_qa.py`)|`Accepted`|`15` routes × dark/light × `6` viewports, `0` errors/overflows; WebKit/real Safari manual refresh pending|
|SQLite Django regression|`Passed`|**`281/281 OK`** (`21.762 s`); zero migrations; `db.sqlite3` SHA-256 preserved|


## Complete Student Journey & Auth Addendum (29 December 2026)

|Capability|Status|Boundary|
|---|---|---|
|Public entry, email registration, invites, verification & password recovery|`Accepted offline`|Native Django auth (`invite_only` default), SHA-256 tokens, local mail backend (`INR 0`), zero Supabase Auth|
|Resumable 7-step onboarding & legacy preservation|`Accepted offline`|`StudentOnboarding`; existing users keep history & can skip/resume|
|Full-syllabus chapter confidence matrix (`confidence.js`)|`Accepted offline`|Dynamic canonical syllabus chapters; unanswered NEVER saved as `0%`|
|Versioned 4-stage adaptive diagnostic blueprint|`Accepted offline`|High-confidence chapters never skipped; honest missing-inventory notes|
|Proficiency bands, calibration & printable baseline report|`Accepted offline`|Family independence (`>= 2` families), no fake exam score predictions|
|Atomic roadmap confirmation & Continue Learning|`Accepted offline`|Reuses authoritative `study.planner` & `engine.queue` (no competing scheduler)|
|Read-only 11,167-question quality audit|`Completed`|`L1:4372 / L2:5766 / L3:975 / L4:54`; `0` Approved; `0` structural defects|
|Pending persistent migration (`study.0012_journey_auth`)|`Pending upgrade`|Not applied to personal `db.sqlite3` or Supabase — requires backup + rehearsal|
|SQLite Django regression|`Passed`|**`289/289 OK`** (`26.545 s`)|


## Phase 48 Combined Milestone (29 December 2026)

|Phase|Status|Evidence|
|---|---|---|
|48.1 Personal SQLite `0012_journey_auth` upgrade|`Verified`|`51/51` data tables exact match, `33` migrations, `60` tables, `0600`, backup verified|
|48.2 Master 11,167-question quality audit|`Completed`|`3,814 → 691` flags (false positives resolved), `0` structural defects, `0` Approved|
|48.3 50-chapter coverage CSV & manifests|`Completed`|`26/50` `>= 20` families, `24/50` below target, `12` private manifests in `.audit/phase48/`|
|PostgreSQL `17.12` journey/core regression|`Passed`|**`97/97 OK`** (`18.310 s`, PG stopped cleanly)|
|Live `:8000` & desktop sidebar geometry|`Verified`|`sidebar=256px`, `main_left=288px`, `h1_top=112px`, `0` overflows; Safari WebKit manual check pending|


## Phase 48.4 Actual Academic Production (29 December 2026)

|Item|Before|After|Boundary|
|---|---:|---:|---|
|Substantive Pending / Distinct families|`11,167` / `2,092`|**`11,378` / `2,303`**|`+211` original Pending (`0` Approved)|
|Chapters `>= 20` distinct families|`26 / 50`|**`50 / 50`**|`0` weak chapters remaining|
|Thin explanations (`< 20` chars)|`30`|**`0`**|`100%` scientifically enriched|
|Provisional `L3` / `L4`|`975` / `54`|**`1,129` / `73`**|Long-term targets `3,000` / `667` still open|
|Diagnostic / Retest / Retention / Mock reserve|`68` / `56` / `59` / `362`|**`134` / `106` / `100` / `479`**|Pending candidate pools only|


## Phase 48.5 — Historical NEET Intelligence & Private Preview (29 Dec 2026)
- Historical PDFs extracted offline (native Apple Vision OCR + `pypdf`, ₹0): `9` unique PDFs, `8` distinct exam sessions (`2020–2026` incl. `Re-NEET 2026`), `1,285/1,520` (`84.5%`) questions extracted, `178` coaching keys (`0` official NTA keys), `rights_verified=False`.
- Private Preview workspace (`study.0013_private_preview`, default disabled, enabled for `areeba` with `is_staff=False`): `/preview/`, `/preview/questions/` (`11,396` substantive Pending Qs, `2,321` families, `56` stubs inspect-only, `24` demo, `0` approved), `/preview/access/`, `/historical/`, `/map/` (`50` chapters / `265` concepts + connected draft docs/formulas/misconceptions), live full-syllabus Preview diagnostic (`/onboarding/diagnostic/`, `/diagnostics/`).
- Original structured-format batch: `+18` Match/Statement/AR families (`orbit-phase485-structured`, Pending, NOT PYQ).


## Phase 48.7 + Phase 49 (29 Dec 2026)
- Unified Workspace Resolver (`study/workspace_resolver.py`), focused 9-step onboarding wizard (`study.0014_student_journey_v2`), `PreviousNeetAttempt`, `BaselineReportSnapshot`, `3–8 hr/day` capacity scenarios, master roadmap atomic `StudyPlan` activation, unified dashboard (`Start today's study →`), AI Brain `get_student_journey_context` + all `265` concepts in `/brain/` & `/mentor/`.
- Real Chrome E2E Journey A verified across desktop (`1440×900`) & mobile (`390×844`, `overflow=False`).

## Phase 50 — Production Packaging & Pilot Readiness (29 Dec 2026)
- Zero-dep Port-443 HTTPS email backend (`study/email_backends.py`: Brevo & Resend APIs), portable non-infringing runtime bundle (`intelligence/data/` + `intelligence/data_paths.py`), Render Free Blueprint (`render.yaml`, `build.sh`, `start.sh`, `Procfile`, `requirements-production.txt`, `.env.production.example`), session/CSRF cookie hardening & `/healthz/` SSL redirect exemption.
- Dual-backend regression GREEN (`364/364` SQLite + `364/364` PG `17.12` + `1/1` `orbit10k_checks`), double-pass PG `17.12` academic pack rehearsal GREEN (`11,518` Qs, `0` approved, `0` dupes), read-only Supabase preflight verified (`32` migs, `54` tables, `pgvector 0.8.2`). Live hosted deploy awaits explicit owner approval.
