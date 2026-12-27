# Phase 5A · offline AI foundation
The intelligence Django application is opt-in. It provides offline extractive responses and feature hashing with no network client or provider key. /ai/ is an authenticated source lab. The dashboard link remains safe in disabled mode before the new schema exists.

1. views.lab resolves the signed-in user and workspace. rag.answer blocks active assessments, validates the request and asks retrieval.retrieve for permitted evidence.
2. The rights and source lifecycle in documents.py controls all indexed knowledge. retrieval.py handles model-aware batches, portable cosine and optional extension ranking. See [RAG architecture](RAG_ARCHITECTURE.md).
3. rag.context minimizes existing mastery or planning information. Prompt excerpt-1 confines evidence to data. The provider selects a quote. Django validates it, checks live eligibility again and renders the citation. No general model knowledge or agent actions are allowed.
4. gateway.dispatch handles text, structured replies and embeddings through the providers.Provider protocol, immutable Model identity, Reply usage and normalized Failure categories. Inspect availability() to discover capabilities. Unrecognized models cannot run. The two text routes and two embedding versions are offline fixtures. Request limits, reservations, cooldown and retry policy are [documented separately](AI_BUDGET_POLICY.md).
5. Only ingestion and review services change source records. The AI path records consumption and may cache derived data. Planning, assessment, knowledge graph, corrections, grades, retention and evidence retain their existing authorities.

## Future providers

Future adapter should accept bounded context and versioned prompts, retrieve authorized reviewed references, validate structured proposals against registered IDs, enforce spend and timeout limits, and log minimal operation metadata. Reject unsupported claims. Keep grading, evidence, answer keys and plan capacity under application control. Evaluate with reviewed fixtures before enabling.

## Phase 5A.3 · controlled integration

intelligence.groq.Groq implements the Provider contract for one model. The authenticated web lab still resolves offline adapters only. The opt-in disposable acceptance runner sets a context-local provider for the calling task and resets it on exit. Gateway dispatch uses the normal reservations, circuit checks and Usage records with a distinct synthetic policy, no retry, no fallback, one workspace and a hard output limit. The existing RAG service still owns retrieval, guards, validation and citation mapping. The synthetic route bypasses answer caching so a local cache hit cannot count as live generation.

No arbitrary prompt endpoint, live chat, question generation, AI writes to academic decisions, external embeddings, hosted AI deployment or hosted student traffic. Local Python feature hashing uses existing project code and standard library functions. There are no third-party model weights, separate model license or inference server. The future host must independently provide Django, Python, PostgreSQL connectivity, trusted certificates, process memory, CPU and network egress. No Mac process is inherently required by the algorithms. Production hosting compatibility remains unverified.

## Phase 5A.5 · provider routing foundation

The existing interfaces now model the Gemini Flash-Lite candidate and its declared capabilities, published free eligibility, synthetic-only privacy boundary, context capacity and fixture limits. The adapter implements the official GenerateContent REST JSON contract using Python's existing HTTPS library. The existing gateway owns reservations, response validation, circuit state and usage settlement. The provider reads Gemini usageMetadata separately from completion parsing and records candidate and thought counts in its private journal. The shared RAG pipeline preserves the same local embeddings, source versions and citation IDs.

Only explicitly installed acceptance adapters participate in remote-style synthetic tests. Existing web behavior stays local. The Gemini REST transport has an activation guard that remains disabled. This foundation adds no AI SDK, embedding API, persistent schema or student-facing provider selector. See [routing contract](AI_PROVIDER_ROUTING.md).

## Phase 5B · AI Mentor orchestration layer

Added `/mentor/` inside `intelligence` (`0002_mentor`, 6 additive tables, memory service, minimized read-only `study` context builder, strict validators & leak guard, 9 teaching modes, and read-only `MentorFeedbackAdmin`). Runs strictly offline (`DataClass.PRIVATE`). See [MENTOR_ARCHITECTURE.md](MENTOR_ARCHITECTURE.md) and [MENTOR_MEMORY_POLICY.md](MENTOR_MEMORY_POLICY.md).
