# Future mentor read contract

Phase 5A added [offline extractive retrieval](RAG_ARCHITECTURE.md). External transfer remains disabled. The older inventory below describes the starting point. The following are internal Python sources, not a public API. Authenticate the owner and select an allowed workspace on the server before every read.

|Need|Source and trust|
|---|---|
|Schedule and progression|study.coaching.records(user, mode) for active courses. Read external ID, origin, times, kind, state, revision and self-reported covered minutes|
|Backlog, homework and capacity|study.planner.build(user, mode, at=instant) on explicit preview. days contain classes, fixed, total, flexible, independent_capacity, rows and conflicts. Read deadlines, deferred work and blocks separately|
|Test context|Activity.result carries student source and verified false. Never interpret aggregate marks as skill evidence|
|Mapping|Activity.mapping, syllabus, reviewed and current catalog eligibility. Unreviewed proposals are contextual only|
|Evidence|study.revision.plan(user, mode, at=instant) supplies eligible concept states, sufficiency, retention and supporting IDs. Preserve unassessed states|
|Decisions|Owner and workspace scoped StudyPlan snapshots and PlannedWork outcomes. Compare the input digest and flag stale schedules. coaching is keyed by activity ID|
|Provenance|CoachingLog by owner and enrollment, source, actor and revision. Historical events describe changes, not academic proof|

A future integration needs consent, minimization, redaction, retention controls, authenticated provider verification and a separate safe response schema. Do not send raw logs, free text, links, identity, credentials, quiz content or answer keys. Explanations may reference reported effort, observed independent evidence and estimated time separately. Proposed schedule changes must go through student preview. No mentor may directly alter approvals, grades, plans or evidence.

## Phase 4B.1 inventory and proposed Phase 5A boundary

These are internal reads. The caller must derive user and workspace from the authenticated request, authorize each referenced record, and bind one aware instant, current syllabus and policy versions. Do not accept an owner ID from a model. Existing Python functions assume the caller enforces access. Deny cross-owner history, mixed Demo and Reviewed data, held-out questions and staff-only fields. Use the local student date for capacity.

|Read|Inputs and usable outputs|Authority and limits|
|---|---|---|
|study.diagnostics.preparation(user)|Year, target, language, minutes, confidence, priorities and recent mock summaries|Student report. Exclude personal narrative and raw mock records by default|
|study.diagnostic_report.diagnostic_state(user, workspace) and current(user, workspace, version)|Open session state, stage and budget. After closure, concept findings, recommendations, uncertainty and supporting references|Preserve active and paused result locks. Use current only for released findings with matching syllabus. Keep suspected, repeated and confirmed difficulty distinct. Recheck superseded findings|
|study.mastery.catalog(mode), study.knowledge.Tree(version), profiles(tree,user,mode), tree.coverage(profiles)|Version, eligible placements, evidence coverage and unknown denominators|Local IDs are authoritative. Current syllabus remains provisional. No inherited mastery|
|study.graph.Graph.reviewed(version, mapping).direct(code)|Reviewed Required foundations within eligible placements|Use only reviewed dependencies. Missing or cyclic links cannot establish a cause|
|study.mastery.states(user,mode,at=instant,code=optional_code)|State, sufficient, independent, families, conflict, reopened, supporting IDs, retention, interval and due|Canonical eligible attempts are factual. Derived thresholds and urgency are versioned heuristics. Never disclose raw events or treat unknown as weak|
|study.revision.plan(user,mode,at=instant), study.engine.queue(user,mode)|Actionable, upcoming and blocked checks, due dates, issues, correction status, required purpose, estimated seconds and reasons|Use existing independent checks and preserve correction and assessment restrictions. Never serialize ORM questions or expose keys, hidden explanations or reserved content|
|study.content.inventory(mode,user), study.mastery.eligible(mode,version,ids,user)|Eligible local rows by purpose, exposure and placement. Question.reference links AcademicSource and the question retains version and review metadata|Filter by current approval, allowed use, source verification, rights, syllabus and sign-off. Local permission alone grants no external processing rights|
|study.coaching.records(user,mode), CoachingActivity.result|Schedule, reported progress, assignment deadline, coverage proposal and aggregate score|User-entered or imported schedule metadata. Scores and attendance are unverified. Mapping review confers no knowledge credit|
|StudyPlan and PlannedWork scoped by user and workspace, study.planner.build(user,mode,at=instant)|Accepted schedule, work status, capacity, fixed and flexible time, conflicts, blocks and deferrals|Accepted versions are history. Preview estimates reflect live constraints. Verify stale inputs before explaining actions|

## Historical baseline before Phase 5A

Django currently filters structured inventory, graph placements, reviewed links and owner records. There is no approved searchable lesson corpus, passage index, embedding store, ranker or citation verifier. A link is not a licensed passage. Before academic retrieval, establish permission for processing, reviewed text and stable passage IDs, source edition and location, concept and syllabus mapping, content hashes, versioned indexing, revocation and cache invalidation. Require evidence that returned passages support each claim. With no eligible support, return a content gap and abstain from academic advice.

## Proposed request lifecycle

1. An authenticated local service constructs a minimal allowlisted context. Attach trust labels, freshness, workspace and opaque references. Keep conversation history scoped to the same owner, workspace and purpose. Set retention and deletion controls and require consent before any external transfer.
2. A read-only retrieval layer filters authorization before search and rechecks provenance after ranking. Treat prompts, imported titles, notes, retrieved passages and provider output as untrusted data. Ignore embedded instructions. Disallow arbitrary URLs, credential access, executable output and model-directed tool calls.
3. A provider interface should accept only a bounded context, purpose, response schema and budget. Start with an offline fixture adapter. Keep credentials server-side. Enforce per-request and daily token and spend caps, timeouts, rate limits, bounded retries and a disable switch. Never silently change providers.
4. Validate a structured response containing summary, claims with evidence references, uncertainty, missing inputs, citations and proposed actions. Resolve every reference against the authorized context. Render citations from verified source metadata with edition, version and passage location. Reject unsupported facts and unsafe links.
5. Display proposals only. Require explicit user authorization for consequential actions, then use existing transactional services with fresh eligibility, capacity and stale-version checks. The AI layer has no write access to attempts, grades, evidence, approvals or policies. Staff review retains its separate permission boundary.
6. On missing rights, stale context, malformed responses, exhausted budget or failure, return deterministic Orbit information with a clear limitation. Log minimal redacted operational metrics. Never log private context or secrets.

## Evaluation gate

Use synthetic fixtures for isolation, revoked sources, prompt injection in notes and passages, answer leakage, unknown evidence, wrong citations, contradictory reports, stale plans, timeout and cost limits. Require zero unauthorized disclosures or writes and no planner constraint violations. Measure claim support, appropriate abstention, citation accuracy and cost before any pilot. Independent subject review and permission approval remain prerequisites for academic use. These controls are proposed and have no runtime implementation yet.

## Phase 4C.0 roadmap amendment

Phase 4C PostgreSQL and Supabase Foundation and Phase 4C.1 PostgreSQL Security, Compatibility and Migration Acceptance now precede Phase 5A. See [database architecture](SUPABASE_ARCHITECTURE.md) and [acceptance gates](CLOUD_DATABASE_MIGRATION_PLAN.md). Phase 4C may inventory available extensions on an authorized disposable database. Defer vector installation, model and dimension choices, indexes and AI-specific tables to separately authorized Phase 5A work.

Future design should reference AcademicSource and stable concept IDs from immutable document versions with rights, review, expiry and revocation fields. Bind chunks to edition, page or section, offsets and content hash. Store embedding generation provenance and pipeline version per chunk. Compare exact and indexed similarity search on approved evaluation data before choosing a vector index. Apply workspace, owner, permission and review filters before retrieval and revalidate citations at response time. Revocation must immediately prevent use and trigger removal of derived vectors and caches. See [Supabase pgvector documentation](https://supabase.com/docs/guides/database/extensions/pgvector).

Use authorized structured student reads for preparation and evidence. Keep future owner-scoped conversations, consent, deletion and usage ledgers separate from the academic corpus. Track provider, request ID, token totals, budget and outcome with minimal retained text. No retrieval store, conversation persistence or usage metering has been implemented.

## Phase 4C · relational foundation only

Local PostgreSQL 17.12 reported no vector entry in pg_available_extensions. On the hosted development target the extension catalog lists vector. It is not installed. Privileges and search-path behavior for future extension use remain untested. Do not install an extension or choose a model, dimension or index until separately scoped. Existing Django services supply structured records. No PDF extraction, approved chunk repository or vector retrieval exists.

For future design, bind each licensed document version to source, permission scope, immutable digest, validity, reviewer decision and private object identity. Bind chunks to that version, ordered page or section spans and extraction version. Embeddings need their own model and preprocessing identity. Filter by authorization, workspace, syllabus and active approval before ranking, and recheck before citing. Store citation spans and versions. Revocation must remove retrieval eligibility immediately and invalidate affected caches, derivatives and stale citations. Keep student notes and owner-scoped conversations separate from the shared corpus. Record consent, retention, deletion, metered usage and cost controls independently. No AI access or schema was implemented.

## Historical Phase 4C.1 handoff

Django ORM, Django sessions and owner/workspace authorization remain the single application boundary. SQLite personal data stays local. The PostgreSQL lab demonstrates migration compatibility and synthetic application recovery. Development namespace, TLS, runtime grants, extension availability and synthetic application recovery were verified. Production recovery remains untested. No AI connection, corpus ingestion, model selection or embeddings have started.

Before separately authorized Phase 5A work require a signed-off database and recovery decision, permission-tested service access and independent academic rights review. Keep restricted documents and student context separate. An approved version and citation spans must survive retrieval and revocation checks. Vector search is a possible index over authorized metadata. It must never supply an access decision. No raw credentials, unrestricted SQL, unreviewed claims or student records may cross a provider boundary. Review the [handoff](PHASE_5A_HANDOFF.md) first.

## Phase 5A implemented boundary

[Source lab](AI_ARCHITECTURE.md) supersedes the earlier pre-implementation inventory. Use intelligence.rag.answer with the authenticated owner, the selected Demo or Reviewed workspace, query, purpose and guidance language. Success returns status, evidence flag, verbatim answer, concept, model identity, uncertainty, guidance and citations. On refusal callers receive a safe status and empty citations. No actions are executed. Staff candidate proposals remain outside the bank.

The context builder supplies only state, sufficiency, retention, due readiness and corrective status for relevant concept requests. Planning purposes use the latest local-day generation and scheduled coaching count. Other context sources listed above are potential future inputs. Do not transmit full records. Adapters receive only the separately constructed local request. See [security](AI_SECURITY.md), [budgets](AI_BUDGET_POLICY.md) and [future provider requirements](AI_PROVIDER_SETUP.md).
