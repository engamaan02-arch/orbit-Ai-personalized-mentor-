# Multi-provider AI routing · Phase 5A.5

## Scope and model registry

The shared Provider interface still exposes `invoke(capability, payload, timeout, max_output)` and returns Reply or a normalized Failure. Model identity includes provider, name, implementation version and vector dimension. The existing offline adapters and feature hashing remain available through the existing web workflow. Groq and Gemini are external candidates with distinct immutable profiles in intelligence/providers.py.

|Model|Published context / output ceiling|Provider input types|Orbit callable capabilities|Privacy eligibility|Orbit fixture maximum|
|---|---|---|---|---|---|
|openai/gpt-oss-20b|131,072 / 65,536|Text|Text, structured|Synthetic only, closed existing allowance|5 attempts per prior authorized batch|
|gemini-3.1-flash-lite|1,048,576 / 65,536|Text, image, PDF, audio, video|Text, structured|Synthetic developer fixtures only|3 attempts per proposed batch|

The profiles record configured target languages English, Hindi and Hinglish and describe reasoning suitability. Subject accuracy, language quality, actual latency and provider account entitlements remain unvalidated. Remote embeddings, image and PDF calls are not callable. Limits and capability declarations are versioned in the application. The Gemini transport is hard disabled by the current code. Both external entries are disabled in the web availability view.

## Selection contract

`DataClass` distinguishes synthetic, public academic, private, restricted and sensitive data. An internal acceptance caller can pass `data_class=DataClass.SYNTHETIC`, a preferred allowlisted model and an optional latency budget. These are server-side arguments. The web form cannot supply them. The historical single Groq acceptance adapter retains its closed fixture contract. Provider selection runs in the existing gateway, with a context-local fixture adapter or pair explicitly supplied in test settings. Ordinary web routing uses offline extract and offline quote.

External selection admits only supported text or structured capabilities, the Demo workspace, eligible fixture purposes (summary or explain), a published free profile and an explicitly installed adapter. A model is skipped if unavailable before dispatch or incompatible with the capability, privacy classification, context bound or requested latency budget. Order is Groq then Gemini among installed eligible candidates, unless the caller prefers Gemini. Changing a model identifier to an unreviewed model fails closed. The proposed 15-second external socket timeout is a routing ceiling, not a measured latency SLA. A lower configured timeout is respected. Input byte limits and fixed fixture validation further constrain actual outbound requests.

The gateway can select the subsequent eligible provider when the earlier candidate is unavailable before reservation. After a remote attempt is reserved and fails, it stops. Quota and cooldown refusals also stop an external request, preventing quota evasion. The existing offline transient retry and fallback behavior is preserved. External retries are zero. In Phase 5A.5 all Gemini requests use injected mock transports and there is no new authorization for Groq.

## RAG and accounting

Both adapters use the same retrieval function, approved source/version filters, local embedding model, native PostgreSQL search, context minimization, permission checks and exact citation verifier. A fixed source alias C1 travels externally only in the isolated fixtures. Model replies must return that alias and exact retrieved sentence. Real database IDs and private learning context are excluded from the outbound body. A local answer cache is keyed by owner, workspace, model identity and source/context fingerprint. Remote fixtures bypass the cache, so a cache hit cannot pass live acceptance.

The existing gate lock and Usage rows serialize reservations across providers, models and users. Database request counts are separate from provider token counters. The journal records a reservation, counters before validation, and terminal outcome. Gemini adds candidate and thought counts to derive completion usage when both are known and checks the explicit total. Missing fields remain unknown except where the explicit total establishes a zero. Provider costs remain null. The clock windows count requests in UTC locally. Provider quotas may use different windows, and Gemini daily quota resets at midnight Pacific. A fixed proposed batch and conservative per-attempt reservations are additional controls.

## Future multimedia contract

Defer upload and external image/PDF execution. For a future authorized synthetic image fixture, define a server-generated RGB PNG with known geometry and no text containing private identifiers. Before accepting media, require an authorized source and owner, verified data class, exact MIME/magic agreement, bounded bytes (proposed 256 KiB), decoded dimensions (proposed at most 512 × 512), pixel limit, re-encoding to strip metadata and rejection of animated, malformed or oversized content. Never accept remote URLs or arbitrary file paths. The adapter will construct an explicit inline data part only for the exact fixture and enforce a separately measured image token allowance. PDF work requires bounded pages, safe parsing, permission and source/version metadata and a separate token cap. No model image or document capability is exposed to the current gateway. Keep underlying academic content approval separate from image interpretation.

## Extending the system

A future provider needs an independently verified free model and privacy/legal eligibility, a versioned Model and Profile, a bounded adapter implementing the Provider protocol, sanitized errors and metering, a source-bound response validator and explicit installation in an authorized isolated context. Add the adapter only after review of API and model deprecations, account billing, credentials, input categories and quotas. Add meaningful tests for unsupported capabilities, invalid envelopes, invalid citations, timeouts, reservations and fallback. Use the same Usage and Gate models, existing embedding store and deterministic learning services. Do not introduce provider accounts to bypass quota limits. No student-facing external route is presently supported.

## Phase 5A.6 fixed image fixture

The proposed media contract was implemented only for the canonical in-memory synthetic PNG. The existing structured-output capability accepts the fixed image step and requires exact shape and color fields. No user image capability or upload path is exposed. The Gemini profile fixture maximum increased to four for the authorized exclusive runner. Its default external activation remains disabled. The live image and existing text/JSON/RAG cases all passed. Provider and academic eligibility boundaries remain in place.
