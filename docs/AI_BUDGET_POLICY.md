# Offline budget policy v1

The paid spend ceiling is ₹0. The executable registry contains only local functions. An environment value, valid key or provider listing cannot add routes. Local adapter cost is recorded as zero INR for API usage. The nullable cost field is reserved for unknown estimates. No monetary claim covers hosting or future providers.

|Scope|Limit|
|---|---|
|All attempts|120 per UTC day, 1,500 per UTC month|
|Owner across workspaces|40 per day, 400 per month|
|Provider|20 in a trailing minute, 100 per day, 1,200 per month|
|Model identity|80 per day, 1,000 per month|
|Bounds per call|16,000 serialized UTF-8 input bytes, 4,096 text output bytes, or up to eight normalized vectors of the exact registered width|
|Concurrency|Two reservations, 30 second accounting lease, two local workers, five second caller timeout|
|Recovery|One retry per route for timeout or temporary errors, at most two routes. Two failures or a rate limit opens a 60 second provider cooldown|

The developer may reduce configured values in ORBIT_AI_LIMITS using integer settings. Unknown keys or increases fail closed. Byte estimates and actual provider-reported token fields are separate. Do not use local byte accounting to authorize a network call. A timeout cannot kill a running thread. The worker cap and bounded deterministic adapters limit local work.

Gateway dispatch validates purpose, account, workspace and capabilities first. Every attempted invocation reserves a counted row inside a transaction, using a singleton gate with row locking on PostgreSQL and the existing immediate write transaction on SQLite. One conditional aggregate checks all windows. Provider work runs outside that reservation transaction. Finalization records normalized status and latency, updating the circuit under the same lock. Failures and retries consume capacity. Denials and cache hits are uncharged. A crash leaves a conservative counted reservation whose parallel slot ages out. A quota warning appears from 80 percent or on refusal. Operators should monitor growth of denial and cache-hit records.

Malformed or unsupported replies and citation violations end the request. Fallback can only reach an explicitly approved local adapter and must reserve independently. Both routes share global and user caps. No background retries or delayed paid execution. Stop with ORBIT_AI_STOP=1 on all workers and restart them to reload environment settings. Other Orbit engines run independently.

## Phase 5A.1

Zero authorized external requests. No credentials activated, paid overages or provider traffic. Runtime may update only reservation status, latency and reported or estimated output fields required by gateway.finish, plus reported input. Owner, consumption, purpose and creation fields are protected against runtime UPDATE. The shared application login still has insert access to quota records. Keep database credentials server-only and audit direct writes. External accounting requires a separate policy with verified model-specific token and quota windows. See [provider decisions](AI_PROVIDER_SETUP.md).

## Phase 5A.3 · closed synthetic batch

Only five requests were authorized in total with a 5,000 input and 2,000 completion token ceiling. Each reserved 1,000 input and 400 output, including reasoning. Only short fixed ASCII requests up to 750 serialized bytes could pass both checks. Input reservation leaves room for provider formatting. This is a conservative bound on these fixtures, not a general provider tokenizer. Each response had to report a matching model and consistent counts within the reservation before content checks. Fixed max_completion_tokens=400, low reasoning effort, 15-second gateway wait and socket timeout. One sequential transport, zero retries, no alternative provider. Any failure stops the active execution. A prior content rejection may be followed only by previously unattempted steps after explicit review. No resume after auth, billing, rate limit, transport ambiguity, incomplete reservation or exhausted allowance.

An exclusive mode-0600 journal persists across disposable test DB lifetimes under .audit/phase5a3. Each reservation is flushed before transport. Database rate limits also cap provider and model attempts at five per minute, day and month inside each disposable run. The journal enforces the cross-run limit on this machine. Multi-host budgeting or file loss recovery requires a central durable controller before live multi-user deployment. The normal offline ceilings cannot authorize a live request. External cost is nullable. Free-tier consumption is not a billing receipt.

## Phase 5A.4 · attempt accounting

The 5A.3 grant is spent. Phase 5A.4 has no live allowance. The only external identity in the test adapter remains Groq `openai/gpt-oss-20b`. A key, the machine's journal and the per-run database limits confer no new authorization. No paid model, automatic retry, redirect or external fallback is available. Keep the emergency switch and the separate account checks in [provider setup](AI_PROVIDER_SETUP.md).

Each dispatch attempt reserves one row. A charged row means quota consumption, not a monetary charge. Failure keeps the reservation. An eligible offline retry has its own row and retry index. The gateway locks the gate and reloads the row before transitioning from reserved exactly once. Repeated settlement leaves counts and circuit state unchanged. An attempt cannot be inferred from the number of lines in the journal.

The adapter flushes its reservation before sending, writes a dedicated usage event before output validation, then records the adapter outcome. The gateway records the final application outcome separately. The two may differ if a downstream validator rejects an otherwise valid reply. Count each reported field once per attempt. Completion includes reasoning. A separately reported reasoning subset is retained as diagnostic metadata in the journal only. Never sum the subset again. Provider errors may supply one or both counters. Missing, invalid and out-of-range counters remain null. An explicitly reported zero is distinct from unknown. Missing usage blocks success. The UI labels missing values, and local byte estimates are separate from reported tokens. External cost remains nullable.

The serialized body cap and fixed fixtures limit input size. The provider controls exact tokenization and framing. Input counts are verified on return. An overrun stops further work. The completion cap is sent to the provider. No extra output was allocated to repair content rejection. See the proposed [two-case retest](AI_EVALUATION.md#proposed-live-retest--authorization-required).
## Phase 5A.4 live allowance consumed

Exactly two new requests were sent after explicit owner authorization. Both reported usage. Science consumed 115 input and 51 completion tokens. Grounded English RAG consumed 182 input and 46 completion tokens. The two call allowance is exhausted. No retry or fallback was made. The owner confirmed Free and paid billing off. The API response reported no currency amount, so a post test charge must be checked in the provider dashboard if an independent receipt is needed.

## Phase 5A.5 · provider-specific limits

The registry distinguishes Groq from Gemini and applies separate per-provider and per-model request ceilings within the existing global and user ceilings. Gemini's proposed synthetic batch has at most three attempts, each reserving 1,000 input and 400 completion tokens. Local provider/model request caps are at most three per rolling minute, UTC day and month for this fixture. The three-request ceiling is an Orbit limit with a separate future exclusive journal, not a Google project quota. The project dashboard must show adequate free capacity. No remote retry, automatic paid model or fallback after an attempted request or quota refusal.

Gemini candidate and thought counts are separate in usageMetadata. When valid, their sum is the completion count recorded in SQL, with components in the private journal. Compare reported total with prompt plus completion and refuse unexpected tool tokens, missing counts or over-limit responses. Record available numeric usage before content validation and preserve the existing row-lock idempotency. Unknown counters and costs remain null. Never aggregate Groq and Gemini token counts for a billing estimate. External requests this phase remain zero.

## Phase 5A.6 allowance consumed

Four slots were authorized, with 5,000 input and 1,600 completion tokens reserved in aggregate. Actual usage was 1,164 input and 61 completion, including zero reported thought tokens. Both local database and exclusive file journal counters verified four attempts. No fifth request, retry or model fallback. The fixed image fixture reserves 2,000 input instead of 1,000. The authorization is exhausted. Default live activation remains disabled.
