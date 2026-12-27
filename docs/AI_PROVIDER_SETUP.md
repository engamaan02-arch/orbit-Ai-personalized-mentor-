# Phase 5A provider decision · ₹0 ceiling

Only deterministic local adapters can run. No key, payment method or account is needed. No provider was called. Public documentation was checked during this milestone. It does not prove eligibility for an individual organization or location.

## Local setup

Install the normal requirements in the project virtual environment. The only added dependency is pypdf. The sanitized .env.ai.example contains inert settings. Git ignores .env.ai. Check with `git check-ignore .env.ai` and keep the local file private (0600). Django reads exported variables. It does not source the file itself. Keep the personal and hosted environments off.

|Setting|Meaning|
|---|---|
|ORBIT_AI_MODE|off by default. Only offline enables dispatch|
|ORBIT_AI_STOP|1 stops AI. Only 0 permits the configured mode|
|ORBIT_AI_VECTOR|portable for local exact ranking. pgvector uses the accepted private PostgreSQL extension on development. Keep portable on SQLite|
|ORBIT_AI_EMBEDDING|1 selects 256 local features, 2 selects 128 with a different identity. Both are mock encodings|

Run the [isolated checks](AI_EVALUATION.md) without persistent credentials. Tests set offline mode themselves. The signed-in lab is /ai/ on a migrated disposable instance. It reads the session workspace. For synthetic lesson setup use the [staff service](RAG_ARCHITECTURE.md).

## External decision register

* **Gemini blocked for this audience.** Google's [terms](https://ai.google.dev/gemini-api/terms) require adults and exclude clients directed to, or likely to be accessed by, people under 18. This is relevant even for an adult developer. Unpaid service inputs and responses can be used for product improvement with human review under applicable terms. Do not submit student data. [India appears on the region list](https://ai.google.dev/gemini-api/docs/available-regions). The [pricing table](https://ai.google.dev/gemini-api/docs/pricing) lists free access for Gemini 2.5 Flash-Lite and gemini-embedding-001. [Text model limits](https://ai.google.dev/gemini-api/docs/models/gemini-2.5-flash-lite) list 1,048,576 input and 65,536 output tokens. [Embedding documentation](https://ai.google.dev/gemini-api/docs/embeddings) lists 2,048 input tokens for 001. These technical ceilings confer no quota. [Active RPM, TPM and daily limits](https://ai.google.dev/gemini-api/docs/rate-limits) vary by project. Actual entitlements, region-specific terms and lifecycle are unverified. Do not link [Cloud Billing](https://ai.google.dev/gemini-api/docs/billing).
* **Groq disabled pending verification.** The [Free Plan table](https://console.groq.com/docs/rate-limits) lists openai/gpt-oss-20b at 10 requests/min, 100/day, 8,000 tokens/min and 200,000/day. The [model catalog](https://console.groq.com/docs/models) lists 131,072 context and 65,536 max completion tokens. Free limits take precedence. No eligible free embedding route was confirmed. [Billing FAQ](https://console.groq.com/docs/billing-faqs) describes a payment method for upgrade. Avoid the upgrade. [Data controls](https://console.groq.com/docs/your-data) describe usage metadata retention and exceptions to default inference handling including reliability and abuse logs for up to 30 days or longer if legally required. Batch and other retained features differ. [Trust center](https://trust.groq.com/faq?s=mnkv311dasaqhjy65o1c3) states that customer data isn't used for Groq's own model training. Review the [agreement](https://console.groq.com/docs/legal/services-agreement) before approval. This organization's age, jurisdiction, regional access, data location, actual quotas, retention settings and hard zero-spend status are unverified.

## Separate future checkpoint

1. First verify eligible audience, jurisdiction, terms, retention, quota reset windows and exact model in the official provider console. Require a dedicated free-only project with no billing, credits, paid overage or shared production traffic. Stop if a hard ₹0 ceiling cannot be proven.
2. Only after review, implement and test a narrowly allowlisted adapter with per-model native token counting, rolling windows, provider reset handling, outbound data controls and failure sanitization. No network adapter or cloud key is accepted today.
3. If eligible, the owner would privately create a scoped key using the official dashboard, then enter it in the verified ignored local file using an editor. Never use chat, command arguments, shell history, client JavaScript or screenshots. Verify presence without returning its value.
4. **Wait for separate explicit approval** of the exact model and payload. Proposed maximum is one text request with a synthetic two-sentence circuits passage under 200 input tokens and 64 output tokens, no retry, fallback, tools or student context. Check schema, citations, provider usage and unchanged billing. Stop on any mismatch, timeout or uncertain cost. No embedding call is included.

## Phase 5A.1 verification · 27 December 2026

The decision register above was checked again against provider documentation. No provider account, quota dashboard or API was accessed. No paid or trial plan is approved. Published free tiers are subject to change. A temporary credit balance is insufficient.

|Proposed purpose|Model ID|Free ceilings and capability|Eligibility decision|
|---|---|---|---|
|Gemini generation|gemini-2.5-flash-lite|[Model](https://ai.google.dev/gemini-api/docs/models/gemini-2.5-flash-lite) supports structured output. 1,048,576 input and 65,536 output tokens. RPM, RPD and TPM must be checked per project|India listed. Under-18 audience restriction blocks this application|
|Gemini embeddings|gemini-embedding-001|[Embedding model](https://ai.google.dev/gemini-api/docs/embeddings) accepts 2,048 input tokens. Structured generation is inapplicable. Active request and token quotas unconfirmed|Same India and terms assessment. No free remote embedding route approved|
|Groq generation|openai/gpt-oss-20b|10 RPM, 100 RPD, 8K TPM, 200K TPD in the [Free Plan table](https://console.groq.com/docs/rate-limits). 131,072 context and 65,536 completion ceiling. [Strict structured outputs](https://console.groq.com/docs/structured-outputs) supported|The India billing example does not establish regional access to this free account. [Services agreement](https://console.groq.com/docs/legal/services-agreement) requires adults for cloud access and imposes compliance obligations for apps serving minors. No confirmed free embedding product|

Retain offline/extract/1 and offline/feature-hash/1/256. Only Groq generation merits a conditional future synthetic evaluation. Reconfirm current account terms, training and retention exceptions above, regional access, privacy obligations, model availability, absolute no-billing status and current usage. No third service is needed to test this deterministic system. The commented Groq placeholders in .env.ai.example are inert.

### Future owner steps, only after eligibility and adapter review

1. Open the [Groq console](https://console.groq.com/) using an eligible adult account. Choose an isolated development organization or project. If none exists, proceed only if the console offers a dedicated free environment without payment details.
2. Under organization settings check Billing, Limits and Data Controls. Require Free with no billing method, paid entitlement, automatic upgrade or overage. Require the named model and sufficient remaining capacity. Check retention settings and contractual permissions. Stop if any control is unclear.
3. Only when those checks and a separately reviewed adapter are ready, visit [API Keys](https://console.groq.com/keys). Create a dedicated revocable test key limited to the development environment. Avoid granting administrative access.
4. In the repository verify `git check-ignore .env.ai` returns .env.ai and `git ls-files -- .env.ai` returns nothing. Require a regular owner-only 0600 file. Open the ignored file in a private local editor. Enter the reserved ORBIT_GROQ_API_KEY field only there. Keep ORBIT_AI_MODE=off. Never edit the example with a secret. Do not paste a key in chat or a terminal command. Current Django code does not consume this field.
5. Confirm only readiness, without sending configuration. Separately authorize the exact test after the payload and limits are reviewed. No key or authorization is needed for current offline operation.

### Proposed external test, still blocked

Exactly one synthetic generation request, no retry or fallback. Use the ID above, no tools, 10-second deadline, fewer than 200 provider-counted input tokens including schema and at most 64 total completion tokens including reasoning. Use only the synthetic statement “Fixture B has two blue tokens.” Require a strict object with a single string field answer. Verify requested and returned model, authentication, text, schema, finish reason and reported token counts. Any truncation, timeout, billing uncertainty or schema mismatch stops the trial. Verify provider-reported cost and disable the test key. Exercise quota rejection, retry and timeout through mocks only. No embedding call is eligible. If a future free embedding provider qualifies, require a new separate authorization for one synthetic input of at most 16 tokens, finite values, expected dimension and usage metadata.

## Phase 5A.2 activation checkpoint · 27 December 2026

The preceding decision matrix and owner steps still apply. Rechecked the Groq free limits and model catalog and Google's audience restriction. Groq remains a synthetic-only candidate pending eligibility and implementation. The active allowlist supports offline/extract/1/0, offline-backup/quote/1/0 and local feature hashing (version 1 at 256 dimensions or version 2 at 128). Use version 1 for the smoke fixture. No external fallback or remote embedding provider qualifies.

Verified the ignored, untracked, owner-only .env.ai at repository root and appended only missing fields. Keep ORBIT_AI_MODE=off, ORBIT_AI_STOP=0, ORBIT_AI_VECTOR=portable and ORBIT_AI_EMBEDDING=1. ORBIT_GROQ_MODEL=openai/gpt-oss-20b and ORBIT_GROQ_API_KEY (empty placeholder) are reserved. Django reads exported Orbit settings, has no dotenv loader and has no Groq adapter. Do not source the secret file or enter credentials yet.

Next verify the owner's free-only entitlement, region and controls, implement and test a reviewed external adapter with model-aware limits and redaction, then request separate explicit permission. Proposed cap is one Groq request with at most 199 input and 64 completion tokens including reasoning. Verify the structured text and usage in that single reply. Exercise the statement locally with feature hashing and verify 256 finite normalized values and a local usage entry. No remote embedding request. No retry, fallback or real student material. Current authorized external count is zero.

## Phase 5A.3 · 28 December 2026 · live allowance exhausted

This checkpoint supersedes the earlier pre-adapter and single-call instructions. The owner confirmed adult account access from India, Free plan, no paid billing or overage mechanism, model visibility, inference ZDR and private key storage. The dashboard settings are owner attestations. The public [limits](https://console.groq.com/docs/rate-limits), [catalog](https://console.groq.com/docs/models), [structured output](https://console.groq.com/docs/structured-outputs), [API reference](https://console.groq.com/docs/api-reference), [billing](https://console.groq.com/docs/billing-faqs), [terms](https://console.groq.com/docs/legal/services-agreement) and [data controls](https://console.groq.com/docs/your-data) support the above review. A universal India guarantee was not established. Treat access and limits as changeable.

The only approved test model was openai/gpt-oss-20b. Compact reasoning, strict JSON support, capacity and the Free limits justify this initial test. One science response failed validation and one Roman Hinglish sample passed limited checks. No comparative subject or bilingual quality claim. No external fallback. Official HTTPS chat completions are used directly with TLS verification and no redirect handling. This Mac's Python trust store had zero loaded authorities. The system /etc/ssl/cert.pem bundle passed an independent hostname-verified TLS 1.3 handshake and was provided via SSL_CERT_FILE for the smoke process only.

The local operator used `nano /Users/amaan/Developer/NEET-AI/.env.ai`. Keep ORBIT_AI_MODE=off, ORBIT_AI_STOP=0, ORBIT_AI_VECTOR=portable, ORBIT_AI_EMBEDDING=1 and ORBIT_GROQ_MODEL=openai/gpt-oss-20b. ORBIT_GROQ_API_KEY belongs only in this owner-only ignored file, without quotes, never in the example. Save with Ctrl+O, Enter, Ctrl+X. No need to re-enter an existing valid key. Only the explicit isolated runner reads the file. The local smoke used a temporary pgvector override. Setting ORBIT_AI_STOP=1 stops subsequent provider sends. The five reserved slots are consumed. Do not remove, reset or replay the protected journal. Any further request needs new explicit authorization.

## Phase 5A.5 · Gemini eligibility review · 28 December 2026

The current official catalog and pricing list the stable `gemini-3.1-flash-lite` with free standard input and output. Its documented input and output capacities are 1,048,576 and 65,536 tokens respectively, with text, image, PDF, audio and video inputs, structured text responses and configurable thinking. This is the only newly allowlisted candidate. The stable identifier is preferred for the small fixtures. Paid tiers, premium tools, cached content, trial-credit-only access and alternate models are outside the policy. [Model](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite) · [Pricing](https://aistudio.google.com/docs/pricing) · [Thinking](https://aistudio.google.com/docs/thinking) · [Deprecations](https://aistudio.google.com/docs/deprecations).

India is listed as supported. Google's billing documentation describes an active Free project and the possible verification requirement. Exact request, input TPM and daily limits are project-specific and current values are visible in AI Studio. Daily quota resets at midnight Pacific. We could not verify the owner's actual RPM, TPM, RPD or remaining quota without their project dashboard. Do not copy older fixed limits into the policy. Require an eligible standing Free allowance, with no linked active billing, purchase, credit dependency, auto reload or upgrade. [Regions](https://aistudio.google.com/docs/available-regions) · [Billing](https://aistudio.google.com/docs/billing) · [Rate limits](https://aistudio.google.com/docs/rate-limits) · [Project limits](https://aistudio.google.com/rate-limit).

Google's terms require adult users and prohibit using the API as part of a service aimed at or likely to be accessed by under-18 users. Unpaid submissions and responses may be processed by human reviewers and used for product and machine-learning improvement. No fixed short retention or zero-data-retention commitment for unpaid inference was established. Do not provide confidential, personal or sensitive content. Student-facing Gemini in this NEET project is blocked under these terms. Any separate synthetic smoke test must be an eligible adult developer's isolated test, outside student-facing service use. Confirm actual eligibility before obtaining credentials or making requests. [Additional terms](https://aistudio.google.com/docs/terms).

The pricing page lists text embeddings on Free for `gemini-embedding-001` and `gemini-embedding-2`. The latter supports multimodal embedding on the provider's documented terms. Actual project access and modality-specific limits remain unverified. Neither embedding adapter is enabled. Preserve Orbit's local feature-hash versions and native pgvector retrieval. [Pricing](https://aistudio.google.com/docs/pricing#gemini-embedding) · [Embedding documentation](https://aistudio.google.com/docs/embeddings).

### Conditional manual credential setup

If you are an eligible adult developer conducting a separate synthetic test, open [AI Studio](https://aistudio.google.com/), select a dedicated eligible project in [Projects](https://aistudio.google.com/projects), and check its Free plan, model availability, active quota and absence of a linked paid billing account. Verify enough remaining capacity for up to three requests, 3,000 reserved input tokens and 1,200 reserved completion tokens. Do not activate billing to resolve an eligibility problem. On [API keys](https://aistudio.google.com/api-keys), generate a project-restricted authorization key for the Gemini API. [Key documentation](https://aistudio.google.com/docs/api-key).

Open the existing private file on the Mac with `nano /Users/amaan/Developer/NEET-AI/.env.ai`. Keep these exact settings:

- `ORBIT_AI_MODE=off`
- `ORBIT_AI_STOP=0`
- `ORBIT_GEMINI_ENABLED=0`
- `ORBIT_GEMINI_MODEL=gemini-3.1-flash-lite`
- `ORBIT_GEMINI_API_KEY=` followed by the locally entered key, if eligible.

The private file already contains a nonempty Gemini credential field. It was preserved and has not been tested. If it belongs to the eligible project, there is no need to generate or re-enter a key. Keep the existing Groq fields and other settings. Save with Ctrl+O, Enter, Ctrl+X. The file is owner-only mode 0600, ignored and untracked. No key, screenshot or full environment contents should be shared in chat. The sanitized example contains only empty credentials. The current adapter requires the disabled local setting and has a hard-disabled live transport. Key presence cannot enable external inference.

After these confirmations and separate explicit authorization, prepare a one-shot isolated developer runner for the [three-case plan](AI_EVALUATION.md#phase-5a5-proposed-gemini-smoke-test). No calls are authorized by Phase 5A.5 itself.

## Phase 5A.6 local credential check

The owner confirmed adult developer eligibility, Free-tier project access, billing off, available quotas and unpaid-data limitations. The existing local credential loaded successfully through the actual loader with network connection functions blocked. The local model selector and disabled transport were verified. No provider authentication or currency charge was tested. The credential need not be re-entered. The proposed expanded batch requires separate express approval as documented in AI_EVALUATION.md. The existing consumer/student audience restriction remains applicable.

## Phase 5A.6 live closure

The owner confirmed Free plan, billing off and sufficient project quota and approved four synthetic Gemini calls. All four passed on gemini-3.1-flash-lite. Local credential loading and real authentication succeeded. The default external route remains disabled, and the authorized runner's exclusive journal is closed. Actual provider quota consumption was 1,164 input and 61 completion tokens. No currency amount was returned by the API. Any further request requires new authorization. No changes to the Groq key or existing configuration.
