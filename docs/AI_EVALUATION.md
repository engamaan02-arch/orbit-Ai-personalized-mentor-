# Offline evaluation · Phase 5A

The following are synthetic functional checks. They do not establish educational accuracy, real model quality, safety of a future provider or cloud performance.

|Scenario|Observed outcome|
|---|---|
|A|Markdown retained heading hierarchy and produced one indexed circuits passage. Reindex was idempotent. Alias retrieval found it. Switching vector versions needed reindexing|
|B|A voltage question returned the exact text with the retrieved ID and original version. Hindi guidance selected|
|C|Missing concepts and empty Reviewed inventory returned insufficient with no provider use|
|D|Instruction override markers in document and question were rejected before invocation|
|E|Two transient failures opened the primary circuit. The approved backup served the quote|
|F|Zero caps denied both local routes. No consumed attempt. The planner still returned HTTP 200|
|G|Replacing the passage created version 2. Old vectors were removed and a repeated question returned the new quote. Rights withdrawal blocked the response|
|H|Two owners asking the same question had separate cache entries and usage history|
|I|A synthetic, independently reviewed resource remained separate from Demo. Mapping withdrawal or revocation blocked access|
|J|Unknown citation, unsupported claim and unexpected fields failed without fallback|
|K|A staff-only pending question proposal left the question count unchanged|
|L|With the kill switch set, a Demo diagnostic completed and the learning profile loaded|

The focused fixture also covers PDF extraction and scans, limits, invalid input, duplicate chunks, missing adapters, cache invalidation, partial batch recovery, redaction, assessment interruption, expiry, unavailable vector backend and mid-request permission changes. The two-connection PostgreSQL race admitted one reservation at a daily limit of one. Browser acceptance used installed Chrome with 390 and 1280 CSS-pixel widths.

## Measurements

One synthetic document with 64 distinct short passages and 256 features, locally on the test runner. Ingest and batch index each ran once. Keyword, cold and warm calls report medians of five runs with SQL capture enabled. Cold clears the process cache before each call. Warm still checks live rights and context. Both backends used portable ranking.

|Operation|SQLite ms|PostgreSQL 17.12 ms|SQL statements on each|
|---|---:|---:|---:|
|Ingest|7.05|10.63|14|
|Index 8 batches|46.50|75.51|138|
|Keyword top 3|2.27|3.21|3|
|Cold hybrid answer|14.92|23.40|35|
|Warm hybrid answer|10.32|15.74|17|

The small fixture measures ORM and local adapter overhead. Account for network round trips before hosted use. Indexing and context query counts need profiling at larger scale.

## Reproduction

Run in the project virtual environment without inherited hosted settings. For SQLite use ORBIT_ENV=test. For loopback PostgreSQL follow [lab safety](POSTGRESQL_SETUP.md), confirm the dedicated cluster and empty test target, and use ORBIT_ENV=test with the existing guarded local configuration. Never run these against a persistent database.

```sh
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py test study.browser_checks intelligence.browser_checks
python manage.py test intelligence.benchmark
python -m intelligence.rehearsal
```

The standalone rehearsal always uses fresh in-memory SQLite. Only on the verified PostgreSQL lab also run `python manage.py test study.postgres_checks study.postgres_recovery intelligence.postgres_checks`. See [final counts](TESTING.md).

## Phase 5A.1 · exact native retrieval

PostgreSQL 17.12 and pgvector 0.8.2 in both environments. The private runtime probe inserted three synthetic 256-dimensional values in a temporary typed column. Expected cosine similarity in descending order was ID 2 at 1.0, ID 3 at 0.6, ID 1 at 0.0. Both servers matched within 0.00001. Incorrect dimension and nonfinite input were rejected. Actual ORM retrieval on three synthetic chunks matched portable ranking 2, 3, 1. Synthetic ingestion, source version, prompt, exact citations, owner isolation, empty Reviewed results, model switching, cache hits, replacement, stale vector removal, usage and disabled behavior passed.

|Median of three warmed calls|SQL per call|Loopback ms|Ireland Session pooler ms|
|---|---:|---:|---:|
|Native typed exact order|1|0.16|347.12|
|ORM semantic retrieval with cached query vector|7|4.11|2207.08|

The SQL and application measurements used separate roles in hosted development. Client latency includes network round trips. The observed JSONB sample averaged 122 bytes for very sparse mock vectors. Native 256-wide float32 storage measured 1,032 bytes per value, matching [4d + 8](https://github.com/pgvector/pgvector#vector-type). A 128-wide value would be 520 bytes. Allow additional space for rows, metadata, text, backups and possible indexes. Large dense embeddings are not benchmarked. No ANN index. A 3-item test cannot establish production throughput or ranking quality.

## Phase 5A.3 · live batch closed

Exactly five calls on openai/gpt-oss-20b. No retries. The owner confirmed ₹0 charge. Raw responses were not retained. The local protected journal contains only counts, status, timing and reservations.

|Test|Outcome|Input|Output|Adapter ms|
|---|---|---:|---:|---:|
|Basic|Exact word passed|80|20|1234|
|Strict JSON|Required object passed|122|31|507|
|Scientific explanation|Expected 2 A marker failed|unknown|unknown|unknown|
|English RAG|Exact passage or citation check failed|168|109|1044|
|Hinglish with retrieval|Quote, chunk binding and language markers passed|174|131|1079|

Four captured replies total 544 input and 291 output. The third passed the provider usage check (1–1,000 input, 1–400 completion), but this early rejection did not preserve counts or latency. Overall at most 1,544 input and 691 completion tokens, below 5,000 and 2,000. Exact total unavailable. Usage capture now precedes content rejection. Tests cover this fix and math formatting variants. No live retest. Raw failure causes cannot be reconstructed. The Hinglish check tested selected terms, units and quote identity, not human teaching quality. One of two grounded requests passed. Do not extrapolate citation accuracy.

Local typed native median 0.15 ms (one query), three-chunk retrieval 3.50 ms (seven queries), mocked native RAG 18 and 16 ms. Successful final live RAG took 1,103 ms from the answer call, with ingestion and indexing already complete. Single observations are not production estimates. A separately timed 100-batch local encoding probe used eight short repetitive inputs per batch, median wall 0.668 ms, mean CPU 0.672 ms and traced peak allocation 66,292 bytes. Encoder process high-water RSS 31,588,352 bytes, excluding Django server and PostgreSQL. Normalized outputs repeated exactly. Known voltage and potential difference, current and विद्युतधारा pairs scored 1. Current versus flow of charge and heat versus thermal energy scored 0. The encoder has limited vocabulary and cannot establish broad semantic quality.

## Phase 5A.4 investigation before repairs · 28 December 2026

Reviewed the closed .audit/phase5a3/live.jsonl, the activation checkpoint, runner, gateway and adapter. The evidence identifies the failing **checks**. It cannot recover the precise wording or distinguish every possible underlying model or formatting error. The following are separate findings.

* Science ended with unsupported. In that step the only such check was the expected current marker. The envelope, usage bounds, stop reason and nonempty answer had already passed. The original free-form test coupled correctness to a narrow 2 A pattern. A different unit spelling and an incorrect value could trigger the same status. The later formatting patch still allowed contradictory text merely containing that marker. No saved text proves which occurred.
* English retrieval ended with citation after 168 input and 109 completion tokens. The runner required the correct fixture to be retrieved first. A decoded object had to match the verbatim sentence and single alias C1. The adapter used one rejection for a changed quote, wrong alias or unexpected fields. The record cannot distinguish those cases. The response was refused before display. No evidence of authentication failure, quota exhaustion, bad database configuration or truncation in either case.
* The third failure has no token fields in the original journal. Counts were checked, then output rejection bypassed the original success-only write. The partial 5A.3 fix added counts for some content exceptions, after envelope checks. Separately, gateway.dispatch still finalized every failed row without passing reported counts. HTTP error bodies were discarded. The finalizer could also process a stale reservation twice. The historical science totals remain unknown. Do not infer them from fixtures.
* Reproduce the two rejection paths with invented synthetic variants only. Keep the original ledger read-only and do not send live traffic.

## Phase 5A.4 · deterministic replay of failure categories

The initial four tests reproduced rejection accounting loss on incorrect science, a wrong source alias and downstream validation, plus a false pass on a contradictory claim containing the expected numeral. These are constructed examples. The original live responses were never retained.

The science prompt now specifies a worked equation with no supplied result. The validator checks the full normalized equation for the fixture's voltage, resistance, operation, current and units. It rejects an answer alone, wrong operands, contradictory prose or nonintegral wrong results. This narrower synthetic check does not evaluate general scientific explanations. The English prompt requests verbatim copying including punctuation. The strict JSON schema constrains the alias to C1. Local validation still requires one citation, exact fields without duplicate keys, exact source text and mapping back to the retrieved chunk. Missing evidence has no generative fallback. A length finish is a rejection. Neither failure justified increasing the token limit.

## Proposed live retest · authorization required

Keep the original five-step journal and runner closed. After separate explicit permission, prepare a fresh exclusive two-slot journal and restrict both runner and transport to the two cases below. Verify that configuration with a mock first. Require a current owner confirmation of the eligible Free organization, no billing or paid overages, model access, available quota and inference ZDR. No keys in chat. Use only the isolated loopback PostgreSQL test target and synthetic Demo fixture. No persistent database activity.

1. Science. Require the worked 6 V divided by 3 ohm equation and correct current in amperes, with no additional claims.
2. English grounded retrieval. Require one native pgvector hit, the exact synthetic sentence, a single C1 alias bound to that hit and application acceptance.

Reserve at most two sequential Groq chat completions on openai/gpt-oss-20b. Per attempt allow 1,000 input and 400 completion tokens including reasoning. Aggregate ceiling 2,000 input and 800 completion. No retry, alternate model or cache hit. No embedding call. Expect at most two provider usage entries. The previous English attempt consumed 168 input and 109 output. Science usage is unknown and the revised prompts change token counts. Budget for the full reservations.

Require the expected model, normal stop, valid counters and total on each response, one reservation and one meter event per attempt, a matching SQL outcome and verified ₹0 spend. Stop immediately on any failure, unexpected cost or privacy concern. Preserve reported usage even on rejection. Do not rerun the three successful cases. Even two new passes would only validate these fixtures, not general academic correctness.
## Authorized live retest outcome · 28 December 2026

The owner confirmed Free, paid billing off and ZDR and approved two synthetic Groq calls. The isolated test used `openai/gpt-oss-20b` and native pgvector retrieval. Science returned `I = 6 V / 3 ohm = 2 A`. English RAG returned `The synthetic circuit has a voltage of six volts.` and the retrieved chunk identifier was validated in the application. Both outputs passed. Provider counters were 115 input and 51 completion for science, then 182 input and 46 completion for RAG. The total was 297 input and 97 completion tokens. No retry was sent. The previous three successful cases were not replayed. Initial live acceptance is historically 3/5 and this targeted retest is 2/2. The new accounting path had no rejected provider response in this retest, so rejection accounting is verified by deterministic tests only.

Only the synthetic quotation and arithmetic fixture were checked. Citation validity means the identifier and exact sentence matched the retrieved chunk. It does not establish broad explanation quality or academic source approval. The API response had no currency charge field. The Free and no billing settings were owner confirmed, with no independent post test dashboard receipt.

## Phase 5A.5 proposed Gemini smoke test

Conditionally, after the owner confirms an eligible adult developer account, separate non-student-facing test use, Free-only model access in India, no paid billing or trial-credit dependency, acceptable unpaid-data handling and sufficient active project quota, allow exactly three sequential requests on `gemini-3.1-flash-lite`. This phase makes no Gemini or Groq traffic. Create a fresh exclusive private journal and a positively identified disposable PostgreSQL test environment before activation. The current live guard requires separate authorization and an explicit reviewed runner. Use only synthetic data.

|Case|Expected acceptance|Reserved input / completion|
|---|---|---:|
|Text/authentication|Normal stop with ORBIT and valid usage|1,000 / 400|
|Structured JSON|Object containing answer blue, no other keys, valid usage|1,000 / 400|
|Native grounded RAG|Exact synthetic circuit sentence with C1 bound to the retrieved chunk|1,000 / 400|
|Total|Three requests, zero retries|3,000 / 1,200|

No remote embedding, image or PDF request is included. Media acceptance can be separately reviewed later using the contract in AI_PROVIDER_ROUTING.md. Stop at the first error, budget overrun, unexpected billing or privacy issue. Each request must independently produce a durable usage event and application outcome. Provider cost is unknown unless a billing receipt confirms it. Record provider counters and latency, preserve the old Groq journals. The student audience restriction remains an independent deployment blocker.

## Phase 5A.6 proposed isolated Gemini acceptance · 28 December 2026

The owner confirmed adult developer eligibility, the existing Free project, billing off, available model quotas and unpaid-data handling. Offline credential verification used the actual application read_key function with network connection calls blocked. It returned a nonempty syntactically valid credential from the protected local file. Model settings and the disabled live guard passed. This confirms local loading only. Provider authentication remains untested.

Propose one sequential isolated developer batch on `gemini-3.1-flash-lite`. The existing three text fixtures combine authentication and text generation in one request. Use a dedicated fourth media fixture only after the adapter and the one-shot runner have passed offline checks. The provider catalog already reviewed on this date lists text, structured output and image input for the selected model. [Model reference](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite).

|Step|Fixture and success condition|Reserved input tokens|Maximum completion tokens|
|---|---|---:|---:|
|1|Authentication and text. Exact ORBIT with expected model, normal stop and valid usage metadata|1,000|400|
|2|JSON. Exactly the object with answer blue, without extra fields or duplicate keys|1,000|400|
|3|Native grounded RAG. Retrieve the existing synthetic voltage sentence using local embeddings and pgvector, require exact quote, single C1 alias and valid local chunk binding|1,000|400|
|4 (conditional)|Image. Generate a deterministic 256 × 256 RGB PNG in memory containing a single solid blue square on white. Send only that verified fixture and ask for JSON with shape square and color blue. Require exact fields and known answer|2,000|400|
|Maximum proposed|Four requests, no retries|5,000|1,600|

The initial three fixtures have a combined reservation of 3,000 input and 1,200 completion tokens. The fourth uses a conservative 2,000 input allowance pending actual image token reporting. These are reservation ceilings and expected maximum usage for the batch. Actual provider token counts and the input framing/vision tokenization are unknown before the call. Count visible and thought tokens together in completion, verify provider totals and stop on excess. No token-count endpoint, model discovery call, standalone authentication call, fifth call or retry is included. Provider quota may be lower than Orbit's proposed ceilings. Confirm the project still permits four requests, 5,000 input tokens and 1,600 completion tokens if the image case is included. Free tier and billing status are owner attestations.

Before live execution, prepare a fresh exclusive mode-0600 batch journal and a verified disposable PostgreSQL test database. Restrict transport and adapter to the authorized fixtures, preserve the hard-disabled default, and mock the complete runner. The current Gemini adapter supports the first three only and has a three-slot cap. For step 4, add a narrowly scoped image capability and exact generated-byte allowlist, validate PNG magic, decoded type, dimensions, byte/pixel limits and strip metadata. Keep image data in memory and do not accept arbitrary images, files or URLs. Exercise the media request with mocks and increase the one-shot cap only to the authorized count. If media validation cannot be completed, run only the three text cases. No media file upload or student-facing client is permitted.

Each attempted request consumes its slot even on error. Flush reservation and usage before validation, settle the application result, record latency and provider counters, and stop immediately on any security, privacy, payment, quota, transport or validation failure. Preserve the original Groq integration and closed journals. Currency charge is unknown absent provider receipt, and the budget is strictly zero. No Gemini or Groq request has been sent for this preparation. Actual live execution requires separate express permission. The provider's age and audience terms independently block Gemini student-facing use.

## Phase 5A.6 actual live outcome

Four authorized requests completed using Gemini GenerateContent on gemini-3.1-flash-lite, with local native pgvector and the generated non-personal 256 × 256 PNG fixture.

|Step|Accepted response|Input|Completion|Gateway latency|
|---|---|---:|---:|---:|
|Authentication / text|ORBIT|10|2|10,452 ms|
|Structured|{"answer":"blue"}|11|6|939 ms|
|Grounded RAG|The synthetic circuit has a voltage of six volts. (validated C1)|37|34|7,326 ms|
|Image|{"shape":"square","color":"blue"}|1,106|19|2,140 ms|
|Total|4/4|1,164|61|—|

The provider reported zero thought tokens in these responses. All counters matched the provider totals and the scoped SQL usage outcomes. The one-shot journal recorded exactly four reservations, four durable usage events and four successful outcomes. Zero retries or additional requests. Free plan and billing disabled were confirmed by the owner. The API provided no currency charge and no independent receipt was inspected. Only these four synthetic checks were evaluated, including exact quotation and the single simple image. The student-facing age/audience and academic gates remain in effect.

## Phase 5B · Mentor offline acceptance (28 December 2026)

All 16 synthetic scenarios (A–P) plus revocation, false-mastery-claim, proposal/redirect, PG concurrency (`request_id` idempotency + sequential ordering), dual-backend `0001→0002` migration rehearsals, and Chrome desktop/mobile (`1440×900` / `390×844`) passed offline with zero external calls. Full details and benchmarks: [MENTOR_EVALUATION.md](MENTOR_EVALUATION.md).
