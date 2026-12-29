# Local demo limits
- The Phase 3A.1 pilot used 0005_content. Older databases need a backup and restore rehearsal before upgrade. The previous server logged a Review error. The route returned HTTP 200 on an isolated copy after upgrade. The original cause was not established.
- Local HTTP and debug settings trigger five deployment warnings. Before hosting, configure HTTPS redirection (W008), secure session and CSRF cookies (W012, W016), disable debug (W018) and enable HSTS (W004) after verifying HTTPS. Use a production server and follow DEPLOYMENT.md.
- Legacy snapshots retain previously recorded links and statuses, including any historical inconsistencies. Missing or overwritten links cannot be reconstructed. Legacy unfinished attempts have no inferred target. Review uncertain history manually.
- A wrong corrective answer initially stays linked to its target. Use Edit cause & note to identify a different cause or explicitly separate a miss. Confirm the cause before taking the next check. Later edits do not rewrite earlier outcomes.
- Only 24 unverified English seed questions ship with the app. A fresh-family shortage can prevent further independent testing. Guided practice is optional and excluded from independent evidence. The interface is English. Imported language labels do not translate any material. The planner estimates capacity and still lacks calendar integration.
- Unsaved edits exist only in the open tab. Browsers may suppress close warnings, especially on phones. A dismissed or closed tab can lose unsaved work. Retry a failed request. For conflicts compare the saved tab, then continue there. No automatic merging.
- Tested in headless Chrome with two viewport sizes. No physical device or cross-browser acceptance testing. SQLite files, backups and exports contain private data. Keep them local.
- Official rules, broad academic validation, full exam delivery, runtime AI and production hosting remain separate work.

## Phase 3A limits
- Single-answer four-option checks only. Mock and simulation are inventory purposes. Independent mode explicitly consumes single reserved items. No complete timed mock generation or official scoring.
- Review decisions are human attestations. Source flags never establish rights on their own. No reviewed syllabus, NCERT text, authorized PYQs or reviewed diagrams are included. Local static diagrams are public to anyone with server access. Keep private assets out of this directory.
- Duplicate heuristics flag numerical variants and normalize case. They may conflate different case-sensitive notation or miss paraphrases and translations. Inspect before reusing or approving families.
- Bounded all-or-nothing imports, successful batch history and downloadable preview reports. Administrative export includes private answer keys. No file-based update of delivered versions.
- Regrading is synchronous. Finish open attempts before applying a correction. Pre-audit missing history cannot be reconstructed. Benchmarks exclude concurrent writers, physical phones and production database latency.

## Phase 3B limits

- Phase 3B code needs 0006_knowledge_graph. Personal SQLite has been upgraded to 0006. No syllabus was imported, so the personal map shows its empty state. For older files follow [the controlled upgrade procedure](DEPLOYMENT.md).
- Unit IDs and reference pages were reconciled for 2026 only. Detailed subtopics, teaching groupings and edge rationale still need human audit. Class 11/12 tags are internal. No qualified 2027 source or reviewed academic inventory was available.
- Profiles inspect the full visible tree and learner history once per request. The unit list is paginated. Very large single units and deep histories need further measurement. Comparisons rely on placement codes. Ambiguous mappings require human resolution and a new version. No retroactive concept remapping or automatic multi-step investigation.
- The map exposes reviewed links where supplied. No learning resources are bundled. Activity covers submitted checks only. The pilot does not assign strong mastery from sparse evidence.

## Phase 3C limits

- Phase 3C.1 upgraded personal SQLite through 0008_paused_attempt. Use an isolated preview or follow [the authorization and rehearsal procedure](DEPLOYMENT.md). The personal map remains empty.
- The default policy disables Reviewed diagnostics. The preview has six Demo diagnostic questions, two per objective. Investigation can exhaust one objective before confirmation. The remaining demo questions have separate learning and retention purposes. Nine proposed AI items are drafts only.
- The role order and one-hop bound are fixed. Counts, time, weights and evidence thresholds are configurable. Active clocks are soft admission limits. Up to 30 seconds count after last contact. Long network gaps can undercount. Visible idle tabs can keep sending heartbeats. Only persisted answer changes are measurable. Previously delivered families stay exposed even after cancellation.
- Pause permits study, map access and practice outside sampled concepts. Finish practice before resuming. Diagnostic feedback and export remain locked until closure. The latest non-cancelled sample is an overlay. Cumulative concept evidence remains in the usual profile. Sparse evidence, contradictory outcomes and missing inventory cannot support an exam prediction.
- Repeated skill errors can prompt hypotheses. Content labels, prerequisite relevance and evidence thresholds need specialist validation. No real student acceptance, calibrated ability model, physical device test, concurrent production load test or external AI evaluation has been performed.

## Phase 3D limits

- Personal SQLite reached 0009 in Phase 3D.1. Older installations require controlled upgrade. Follow [the controlled procedure](DEPLOYMENT.md). The learning preview uses isolated Demo data only.
- Evidence units, recency, thresholds and priority are configurable heuristics without educational calibration. A recorded correction is self-confirmation. Offline feedback, resource completion and actual attention are unobserved. No full chapter, mixed or mock runner is supplied. Context tags support individual questions.
- Current replay uses current eligibility and policy. Historical snapshots remain separate. Pre-0009 attempts lack recorded transitions. Date-only issue reminders and frozen diagnostic dates may differ from the latest concept schedule. A queue item represents one target per concept. Other issues retain separate notebook history.
- Full reads scale with eligible history and the graph. The blocked section paginates display. Very long histories, large correction batches, simultaneous writers, real devices and longitudinal retention remain untested. Academic use remains blocked.

## Phase 4A · 27 December 2026

- Personal SQLite reached 0010 in Phase 4A.1. No active personal staff account can add planning policies. Admin acceptance used isolated permissions. The built-in policy works without a staff account.
- The local greedy schedule is provisional. Work can remain deferred despite aggregate spare minutes because of fragmentation, commitments, prerequisite gates, exhausted category caps or inventory. Timing uses local minute slots. Only the diagnostic subsystem provides bounded observed active seconds. Reported study and question estimates are approximate. Workspace budgets are separate and do not measure total cross-workspace effort.
- GET checks availability and evidence signals. Updates require preview and acceptance. Time passing alone can change feasibility, and starts recheck it. Change notices can include unrelated inventory edits. A stale launch can require a fresh preview. Protecting a requirement gives preference without reserving a fixed clock time.
- One assessment requirement per concept, one guided opportunity per issue and provisional forecasts through seven days. Forecast capacity is bounded to 366 days. No full paper generation, resource telemetry, external synchronization or AI integration. Browser sizes were simulated in desktop Chrome. High-contention writers, long-term usage and physical devices remain untested.
- Academic pilot remains blocked. Zero approved questions and reviewed links locally. Review and rights for 33 P0 families and three learning resources, reviewed placements and prerequisites, specialist sign-off and syllabus verification are outstanding.

## Phase 4B

- Personal 0011 passed controlled acceptance. No authorized personal coaching mapping reviewer or approved inventory currently exists. Staff tests used fixtures. Exact shared activity metadata can still merge distinct occurrences or miss near duplicates.
- Manual entry and JSON only. External attendance, elapsed attention, score provenance, rights and semantic topic matching cannot be verified automatically. Whole nonnegative score schemes only. No external APIs or provider authentication.
- Recurrence uses fixed seven-day offsets. Changes to individual occurrences require manual edits. Course dates are import bounds. Flexible duplicate matching uses exact metadata, so near matches need student review. Large histories and simultaneous writers have no stress-test guarantee.
- Preview is required after progress changes. Very short slots can defer chunks. Fixed classes may themselves conflict with rest, breaks or one another. Estimated workload and priority have no educational calibration.
- Academic acceptance remains blocked. Existing five local deployment warnings remain. Mobile testing used a Chrome viewport only.

## Phase 4C · remaining limits

- The simultaneous-start IntegrityError reproduced on PostgreSQL is fixed in the exercised path. Two independent connections and one local collation do not establish production concurrency, Unicode equivalence or sustained load behavior. Recheck competing staff edits, assessment starts during revocation, pooled state and timeouts on the intended platform.
- The extracted local PostgreSQL package has no pg_dump or pg_restore. Logical synthetic parity passed. Physical disaster recovery and a PostgreSQL archive restore remain separate acceptance work. No personal cutover loader exists.
- Phase 4C.1 resolved the initial hosted connection and permission checks. PostgreSQL 17.12 lab lacked vector. The managed catalog lists it without installation.
- Academic gates stay closed. The last accepted inventory had zero approved questions, reviewed learning links, reviewed syllabus placements and dependencies. Synthetic approvals only exist during tests. The provisional syllabus, specialist review, permissions and pilot content requirements are unchanged.

## Phase 4C.1 remaining limitations

A verified Ireland session still measured 193 ms median SQL round trips and 7.79 s for the 28-query synthetic planner. Use a closer application host and measure service round trips before wider use. The Data API setting is owner-confirmed. The private schema and object denials were verified independently. No per-student RLS policy, horizontal scaling, failure under load or production hosting was tested. Logical application recovery excludes secrets, roles, grants, sessions and storage. Native pg_dump and pg_restore utilities were unavailable locally. Deployment warnings W004, W008, W012, W016 and W018 are unchanged on local settings. Academic acceptance remains blocked.

## Historical Phase 5A limits before 5A.1

* No external route is approved. No keys or billing are needed. The extractive fixture cannot solve arbitrary problems or translate sources. Free account eligibility and a strict zero-spend guarantee remain unverified. See [provider review](AI_PROVIDER_SETUP.md).
* Native pgvector execution remains unverified. The private hosted runtime lacks database CREATE and extensions schema usage and creation privileges. The extension is available there but uninstalled. Local PostgreSQL lacks the package. Portable synthetic tests are the accepted scope.
* A bounded corpus, small alias vocabulary and literal support checks cannot establish academic correctness. OCR, robust hostile-upload isolation, automatic derivative erasure on permission changes, large-corpus operations, content evaluation and hosted latency testing remain open. Unreviewed content is ineligible. There are zero approved academic questions and resources in the last accepted inventory.
* Both persistent targets remain at the pre-AI schema. Use disabled mode there pending [5A.1](PHASE_5A_HANDOFF.md). Real pilot and production remain blocked.

## Phase 5A.1 · current limitations

The persistent migration and native exact ranking gaps above have closed for development. External models remain disabled. No remote embeddings or inference, specialist approval, large corpus validation, production restore protection or Phase 5B authorization. The real pilot is still blocked. Very small native ORM retrieval took 2.21 s median from this client through Ireland. Reduce round trips and profile near the database before wider use. Table storage remains JSONB, native fixed-width storage was exercised only in temporary probes. Real-world latency, dense vector footprint and search relevance remain unverified.

## Phase 5A.3 · partial external acceptance

The fixed synthetic route worked on Groq Free. The five calls are exhausted. Two of five failed validation, one science format and one exact citation or text comparison. The initial science rejection lost per-call usage metadata. Aggregate upper bounds and the fix are in [evaluation](AI_EVALUATION.md). The owner confirmed ₹0. No broad scientific reliability, multilingual accuracy, privacy suitability for minors, shared production quota coordinator, approved lesson corpus or free hosting capacity was established. The web route remains offline only. Do not authorize student use from this smoke result.

## Phase 5A.4

The third historical live attempt has no recoverable exact counts. The two rejected answers were never retained. New accounting and validation passed offline only. The original journal is closed and must not be replayed. Live behavior of the revised prompts and strict citation schema remains unverified. The test runner is single-host and has no shared production token ledger. Missing usage remains unknown and consumes the reserved allowance. The fixture grammar does not validate general physics explanations. No student traffic or academic rollout is approved.

## Phase 5A.5

Gemini public free-model eligibility and India support do not establish actual project entitlements. Account-level quotas, adult developer eligibility, privacy terms, exact response modelVersion and native provider payload behavior require verification before any live test. Google's terms prohibit use in an application directed at or likely to be accessed by minors, and the unpaid service may use inputs and outputs for improvement. Gemini student-facing activation is blocked. The current REST transport is hard disabled. Image/PDF handling is a documented future contract. Remote embeddings and production-grade distributed live budgeting remain unavailable. Approved academic inventory and syllabus review blockers still apply.

## Phase 5B · offline Mentor limits

- Both personal `db.sqlite3` and Supabase dev were upgraded to **31 migrations / 51 tables** (`intelligence.0002_mentor`) in Phase 5B.6 with `ORBIT_AI_MODE=off`. Native `pg_dump`/`pg_restore` remain unavailable locally (Supabase Free lacks managed PITR). Dashboard Data API OFF remains owner-confirmed (SQL API-role denials verified `24/24`).
- Offline deterministic templates ground quotes faithfully but are **not** generative tutoring; Hindi/Hinglish terminology requires specialist glossary review.
- `mentor_validate.detect_false_premise` covers a small heuristic set of physics relations only (not general scientific reasoning).
- `diagram` mode is text/caption-grounded only (no live student image uploads).
- `mentor_ask_persist` executes 58 SQL queries locally (22.65 ms in-memory SQLite); over remote Ireland Session pooler latency this will need query reduction or closer hosting before live student UX.
- `db.sqlite3` (`0644`) and `.audit/` (`0755`) permissions remain owner-configurable hardening items; browser checks used desktop Chrome viewports only (no physical-device claim).
- Student-facing Gemini/Groq activation, ₹0 API budget, and zero approved academic inventory remain unchanged blockers.

## Phase 5C · offline Question Intelligence limits

- Both personal `db.sqlite3` (`0600`) and Supabase dev were upgraded to **32 migrations / 54 tables** (`intelligence.0003_question_intelligence`) in Phase 5C.1 with `ORBIT_AI_MODE=off`. Personal DB has `0` staff accounts, `24` Demo questions, `0` approved content/syllabus/docs/chunks/embeddings (explaining why Demo questions repeat). Native `pg_dump`/PITR remain unavailable.
- **Phase 5D.1 curriculum/rights limits:** Official NEET UG 2027 syllabus is unpublished as of 28 Dec 2026 (`nmc-2026-map2` provisional). NCERT textbook redistribution/ingestion/hosting is prohibited without formal MoA. `45` Biology and `5` Chemistry concepts still lack strand tags. NTA PYQ reproduction rights remain unverified. OpenStax exact per-book license (`CC BY 4.0` vs `CC BY-NC-SA`) must be checked before ingestion.
- Automated screening (`qi_screening.py`) covers simple Physics/Chemistry formulas and Biology term overlap only — unsupported equations/mechanisms/numericals require specialist verification.
- Paraphrase similarity uses local 256-dim feature hashing (`terms()` synonym list is small), so false positives on shared templates and false negatives on novel paraphrases are possible.
- Difficulty estimates are uncalibrated heuristics (`difficulty_calibrated=False`); no IRT/psychometric calibration exists.
- Offline synthetic generator produces fixture drafts only, not genuine NEET exam-grade questions.
- Private permissions tightened: `db.sqlite3` (`0600`) and `.audit/` (`0700`) resolved. Tracked historical ZIPs in Git remain untouched.

## Phase 5D.2 Findings (28 December 2026)

- **OpenStax 2e AI/LLM ingestion restriction (confirmed from live official prefaces):** *College Physics 2e*, *Chemistry 2e*, and *Biology 2e* are `CC BY-NC-SA 4.0` AND explicitly prohibit LLM training or **ingestion into generative AI offerings** without prior written permission. Quarantined strictly as `EXCLUDED_HUMAN_REFERENCE_ONLY`; **not** ingested into RAG/embeddings.
- **Reused `demo-v1` concept version blocks `Reviewed` lesson docs on `ohm`/`mole`/`cell`:** `study.syllabus.load(..., reuse=yes)` preserves `concept.version == "demo-v1"` for the 3 seeded concepts, and `intelligence.documents.provenance()` rejects `concept.version == "demo-v1"` for `Reviewed` documents (`6` P0 EN+Hinglish docs skipped in disposable RAG check). Needs an explicit Reviewed-version concept promotion or new concept code policy in Phase 5D.3 (do not mutate `demo-v1` silently).
- **Personal DB `0` staff/reviewer accounts:** Blocks in-app `Document` ingestion & review until owner manually creates `content_uploader` and `academic_reviewer` accounts (see [ACADEMIC_REVIEW_WORKFLOW.md](ACADEMIC_REVIEW_WORKFLOW.md)).
- **`40/78` Pending drafts carry heuristic screening warnings** (`phy_manual_review`, `chem_manual_review`, `explanation_alignment`), normal for draft stage before specialist sign-off (`0` Errors).
- **Remaining content gap:** `78` Pending Qs cover `3` P0 concepts + `15` priority chapter units (`21` docs); ~`230+` of the `265` syllabus objectives still have `0` questions/docs (`ACADEMIC_COVERAGE.csv`). Official **NEET UG 2027** syllabus still unpublished.

## Phase 5D.3 Status Updates (28 December 2026)

- **Resolved:** `demo-v1` concept version provenance block on reused `ohm`/`mole`/`cell` (fixed in `intelligence/documents.py`, verified in `test_phase5d3.py` and 36-lesson disposable benchmark).
- **Reduced:** `explanation_alignment` false-positive screening warnings dropped `7 → 1` (`intelligence/qi_screening.py`).
- **Still open:** Personal DB still has **`0` interactive staff/reviewer accounts** (groups configured; owner must run `setup_academic_staff` interactively); **`0` approved questions/docs/resources**; **`0` authorized historical NEET/AIPMT papers**; `195/265` syllabus objectives remain uncovered (`70/265` have draft docs or Pending Qs); NEET UG 2027 official syllabus still unpublished; OpenStax 2e AI/LLM clause & NCERT MoA block remain enforced; local dense semantic model (`all-MiniLM-L6-v2` / `bge-small-en-v1.5`) evaluated on paper only (not downloaded).

## Phase 5D.4 Status Updates (28 December 2026)

- **Closed:** Staff account blocker resolved (`orbit_uploader` & `orbit_reviewer` live); `36` Pending docs + `124` chunks + `124` local embeddings persisted in personal `db.sqlite3`; `500+` Pending MCQ checkpoint passed (`513` / `506` families); Phase 5D.3 PostgreSQL gap closed (`103/103` PG 17.12).
- **Still open:** **`0` approved questions/docs/edges/resources**; **`0` authorized historical question papers & official answer keys** (`23` metadata sessions verified only); `bio_unsupported_claim` (`96`) on chapters lacking full lesson docs; typo recall weak (`1/3`) without fuzzy or local dense embeddings; `56/265` objectives still uncovered; `176/265` partial (`Q` or `doc` only); NEET UG 2027 official syllabus still unpublished.

## Phase 5E Status Updates (28 December 2026)

- **Verified blocker:** Official `https://neet.nta.nic.in/copyright-policy/` requires prior proper permission from NTA before reproducing site material (snapshot saved locally). Historical question-paper/answer-key ingestion remains **blocked pending permission** (`0` papers, `0` keys acquired).
- **Honest gap note:** `56` `p5e-gap-*` rows in personal `db.sqlite3` are explicitly placeholder stubs flagged for subject-specialist replacement — do NOT count them as substantive NEET MCQs. `513` authored Pending MCQs + `58` Pending docs remain `0` Approved.
- **SSL note:** `nta.gov.in/copyrightpolicy` hit local Python issuer cert error; TLS was NOT bypassed.

## Phase 5E.1 Status Updates (28 December 2026)

- **Resolved (engineering):** All confirmed Phase 5E defects fixed (`ingest_pending_lessons --prepare-review`, legacy provenance shape compatibility, `academic_tools` service calls & workspace filtering, formula-only lookup, historical paper/language-scoped key resolution & tie/dropped handling, cross-year dedup without `exam_id`, disjoint chronological holdout, versioned embedding identity `offline/feature-hash/1-alias2/256` & `2-alias2/128`, Guided-only guard for Orbit 10K source, stable PG export ordering). Local PG 17.12 lab stopped cleanly after verification.
- **Important migration/reindex note:** Because embedding alias vocabulary changed version identity (`1-alias2/256`), the `170` old personal embeddings remain preserved but are intentionally ineligible for the new identity — separately reindex only eligible reviewed documents after future Phase 5E.2/approval.
- **Still open / blocked:** **`7,275/10,000`** Orbit 10K items quarantined (`5,000` Biology missing independent evidence; `2,275` Physics/Chemistry mapping limitations); `2` ambiguous + `10` unmapped identifiers out of `580`; `0` approved questions/docs/resources; `0` acquired historical papers/answer keys (NTA permission required); `0` acquired NCERT PDFs (NCERT reader/ePathshala blocked/unverified); `210` theory gaps in personal DB (`154` after separate 56 gap mini-lessons); official NEET UG 2027 syllabus unverified; `ORBIT_AI_MODE=off` / `ORBIT_AI_STOP=1`.

## Phase 5E.2 Status Updates (28 December 2026)

- **Resolved (local personal DB import & recovery):** `orbit10k-map-2` recovered `+250` P/C Guided candidates (`2,725 → 2,975`, `High: 476`, `Medium: 94`, `Unmapped: 8`, `Ambiguous: 2`); controlled personal SQLite import persisted `56` gap mini-lessons, `338` `1-alias2/256` embeddings (keeping `170` legacy `1/256`), `56` gap Guided Qs, `2,975` 10K Guided Qs, and `36` diverse non-cosmetic Pending Qs; `stub_only` dropped `56 → 0` (stubs preserved); `substantive_draft_doc_and_authored_q` rose `55 → 111`; formulas `90 → 120`, misconceptions `65 → 92`. Staff `/qi/` now reads `phase5e2/reports/summary.json` first.
- **Still open / blocked:** **`7,025/10,000`** Orbit 10K items remain quarantined (`5,000` Biology missing independent claim-level evidence; `1,047` Physics + `978` Chemistry unresolved mappings/citations); `154/265` objectives still lack dedicated full lesson docs; **`0`** approved questions, docs, edges, formulas, or misconceptions; **`0`** acquired historical papers/answer keys (NTA prior permission required); **`0`** acquired NCERT PDFs; Supabase intentionally untouched; official NEET UG 2027 syllabus unverified; `ORBIT_AI_MODE=off` / `ORBIT_AI_STOP=1` (`₹0`).

## Phase 5E.3 Status Updates (28 December 2026)

- **Resolved (Pending draft coverage & recovery):** All `154` remaining missing-doc objectives now have EN+Hinglish Pending lesson docs (**`265/265` `substantive_draft_doc_and_authored_q`**, `0` partial/stub-only/uncovered); `orbit10k-map-3` recovered `+50` Physics Qs (`3,025` cumulative eligible P/C Guided); `7` canonical KG gap candidates documented; formulas `141`, misconceptions `119`, acyclic candidate edges `32`, accessible SVGs `10`, diverse Pending families `759`; `/qi/` reads cumulative `map-3` summary cleanly.
- **New empirical finding (retrieval scaling):** At `1,416` chunks, pure 256-dim feature-hash cosine dropped Top-1 from `92.2%` (`124` chunks) to **`70.0%`** (`19/20 = 95.0%` Top-5, `1/2` off-topic `<0.30`). Hybrid BM25+vector reranking and/or local dense embeddings are needed before live student-facing retrieval.
- **Still open / blocked:** **`6,975/10,000`** Orbit 10K quarantined (`5,000` Biology missing independent claim-level evidence across `250` claims; `997` P + `978` C unresolved mappings/citations); **`0`** approved questions, docs, edges, formulas, misconceptions, or SVGs; **`0`** acquired historical papers/answer keys (NTA permission required); **`0`** acquired NCERT PDFs; OpenStax 2e AI/LLM prohibition applies even via NCBI Bookshelf; official NEET UG 2027 syllabus still unpublished; Supabase untouched; `ORBIT_AI_MODE=off` / `₹0`.

## Phase 5E.4 Status Updates (29 December 2026)

- **Resolved:** Removed silent `[:512]` chunk cap (`retrieval.py → 4096`) and silent `[:100]` doc cap (`documents.py::scope_docs → 1000`); stale local server restarted (`/historical/` fixed `404 → 302/403/200`); Hybrid BM25+vector+formula RAG lifted `1,416`-chunk Top-1 precision from `58.9%` (`semantic`) / `70.0%` (`5E.3`) to **`97.8%`** (`97.8%` held-out, **`9/10`** off-topic rejected, `0` permission leaks).
- **Still open / honest caveats:** `1/10` off-topic leak (`"football premier league transfer news"` collides on `"transfer"`); pure-Python uncached scan takes `~135 ms` median over `1,416` chunks; `10/10` SVGs need specialist visual check; benchmark relevance labels are developer-authored (`n=2` typo, `n=7` Hinglish); **`0`** approved academic items, **`0`** historical PYQs, NCERT/NTA/OpenStax blockers unchanged, `ORBIT_AI_MODE=off`, INR 0, Supabase untouched.

## Phase 5F Status Updates (29 December 2026)

- **Resolved:** `SYMBOL_RE` word-boundary fix stopped false `"ea"` collision in `"league"`; `OFF_TOPIC_DOMAIN_RE` + Hinglish `"current aur voltage"` → `ohm` expansion added; `truncated` metadata added to `retrieve_detailed()`. Unified Orbit AI Brain (`/brain/`, `19` allowlisted tools, `27` intents, `9` paths A–I, stale-proposal guard) passes offline tests cleanly with zero schema migrations.
- **Still open / blocked:** **`0`** approved academic items (`ohm`/`mole`/`cell` P0 packets ready for human review), **`0`** acquired historical PYQs/keys (NTA permission required), `6,975/10,000` Orbit 10K quarantined (`5,000` Bio), NCERT MoA & OpenStax AI/LLM clause active, NEET UG 2027 official syllabus unpublished, external providers off (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, INR 0), Supabase untouched. Plan confirmation currently verifies/records idempotent session acceptance and directs users to `/planner/` to persist tasks.

## Phase 5G Status Updates (29 December 2026)

- **Resolved:** Proposal confirmation now **actually applies** canonical `DailyAvailability` + new `StudyPlan` generation atomically (preserving completed `PlannedWork`, rejecting stale proposals, idempotent). Strict pure-Python `svg_safety.py` validator verifies `10/10` staged SVGs and blocks XSS/XXE/external URLs. `16` teaching modes + `4` depth levels integrated in `/brain/` UI.
- **Still open / blocked:** **`0`** approved academic items (all `141` formulas, `119` misconceptions, `10` SVGs, `268` docs, `3,722` Pending Qs await independent specialist review); **`0`** acquired historical PYQs/keys (NTA permission required); `6,975/10,000` Orbit 10K quarantined (`5,000` Bio); external AI off (`ORBIT_AI_MODE=off`, INR 0); Supabase untouched; physical-device testing pending (Chrome desktop/mobile viewports only).

## Phase 6 Status Updates (29 December 2026)

- **Resolved:** Mobile favicon `404` eliminated via inline SVG Orbit favicon; Dark/Light theme system with anti-FOUC + sidebar/mobile nav + accessible password toggle implemented; **`60/60`** Chrome viewport checks clean (`0` errors/overflows); **Journey E** explicitly verified.
- **Still open / honest notes:** Physical-device testing remains separate from Chrome viewport simulation; **`0`** approved academic items, **`0`** historical PYQs, NCERT/NTA/OpenStax blockers unchanged, Phase 7 production hosting not started, `ORBIT_AI_MODE=off`, INR 0, Supabase untouched.

## Master Academic Completion Status (29 December 2026)

- **Resolved:** Biology non-stub Pending cleared target (`5,870 / 5,000`, `1,008` distinct families); total non-stub Pending **`11,167`** (`2,092` families); all `250/250` Biology claims researched (`216` supported, `33` qualified, `1` outdated `orb10-b01-c09` quarantined); duplicate misconception ID `m-b5-co2` resolved (`m-b5-o2`, `119/119` unique); all `10/10` SVG manifest hashes reconciled & safety-verified; `pyq_bulk_importer.py` extended to `2005–2026` AIPMT/NEET.
- **Still open / honest notes:** **`0`** human-approved academic items; Physics non-stub families stand at **`478`** (`22` shy of `500` non-stub target, `506` incl. stubs); **`828`** Orbit 10K items remain quarantined (`288` P + `422` C KG-gap/unmapped + `118` Bio incl. `60` *Gonyaulax* & `58` unmapped); `170` legacy `1/256` embeddings preserved alongside `1,416` current `1-alias2/256`; question-specific `study_question_prerequisites` = `0`; **`0`** acquired historical papers/keys/NCERT PDFs; Supabase untouched; `ORBIT_AI_MODE=off`, **INR 0**.

## Phase 7A Audit Findings (29 December 2026)

- **Resolved:** `config/settings.py` production HTTPS/HSTS/CSRF/`STATIC_ROOT`/`CONN_MAX_AGE` hardening added; `/healthz/` live probe added (`200 {"status": "ok"}`); topological `SyllabusNode` ordering + inactive `orbit_academic_transfer` `uploader` fixed in `academic_transfer.py` after PG 17.12 rehearsal.
- **Open honest notes:** Original authored pack (`1,995` Q) has mild `B=755` answer-key skew in pre-master packs (Orbit 10K is balanced ~25% each); held-out 14-query unaliased paraphrase RAG eval hit `8/14` Top-1 / `10/14` Top-5 (lexical mismatch without dense embeddings); `194` shared chunk boilerplate digests exist across `1,416` chunks; live Supabase transfer & hosted deployment remain deferred.


## Frontend Reconstruction Status (29 December 2026)

- **Resolved:** Safari stale-cache unstyled nav root cause (`?v=20261229-ui2` cache-busting + `<meta http-equiv="Cache-Control" content="no-cache">`), global `bank.css` leakage, unreadable white-on-cream `historical/dashboard.html` warning banner and nested `<main>`, input focus double-border, mobile topbar title truncation, `/learning/` active-nav route mapping, and eager `VariableDoesNotExist` lookup in `base.html`.
- **Honest remaining limits:** Playwright WebKit is **not installed** in this environment — visual QA ran on headless **Chrome** only (do one `Cmd+Shift+R` refresh in real Safari to confirm native WebKit rendering); no formal third-party WCAG 2.2 AA certification; PostgreSQL regression suite was not re-run for this CSS/template-only pass (SQLite `281/281 OK`; zero Python/model/migration edits); all existing academic approval, PYQ rights, and `ORBIT_AI_MODE=off` gates remain unchanged.


## Complete Student Journey & Auth Addendum (29 December 2026)

- **Pending persistent migration:** `study.0012_journey_auth` adds 6 additive tables (`AccountSecurity`, `EmailToken`, `RegistrationInvite`, `StudentOnboarding`, `ChapterConfidence`, `DiagnosticBlueprint`). Personal `db.sqlite3` (`32` migrations, `study.0011_coaching`) and Supabase are intentionally **not migrated yet** — follow controlled backup + restore rehearsal + upgrade before running new auth/onboarding routes on personal data.
- **Email delivery:** Default backend is local `locmem`/`console` (`INR 0`). Production deployment requires configuring an authorized zero-cost/SMTP provider outside Git.
- **Academic & historical blockers:** `0` approved academic questions/docs/edges, `0` authorized historical NEET/AIPMT papers/keys (NTA prior permission required), `3,814` heuristic quality flags (`2,500` Bio / `1,209` Chem domain vocabulary + `91` Phy units + `30` thin explanations) awaiting specialist review, and official NEET UG 2027 syllabus remains unpublished (`nmc-2026-map2` provisional).
- **PostgreSQL & WebKit note:** PostgreSQL `17.12` lab was stopped after Phase 7A; run `study.test_journey_auth` + `0012_journey_auth` rehearsal on PG during the controlled upgrade step. Playwright WebKit binary is unavailable — visual QA verified headless Chrome only.
- **Small UX fix applied post-screenshot:** Renamed `mode` → `reg_mode` on `/invites/` so topbar workspace pill never displays `invite_only`.


## Phase 48 Remaining Blockers (29 December 2026)

- **Resolved:** Personal SQLite `study.0012_journey_auth` upgraded & verified (`33` migrations, `60` tables, `51/51` data tables preserved); `/invites/` topbar `invite_only` leak fixed (`reg_mode`); `3,123` false-positive PCB/unit quality flags resolved (`3,814 → 691`); PostgreSQL `17.12` verified (`97/97 OK`).
- **Still open / blocked:**
  - **Academic approval:** `0` approved questions/docs/edges (specialist review mandatory).
  - **Historical PYQs:** `0` acquired authorized papers/keys (`blocked_zero_authorized_papers_and_keys`).
  - **Difficulty & family gaps:** `L3` (`975` vs `3,000` target), `L4` (`54` vs `667` target), Physics non-stub families (`478` vs `500`), `24/50` chapters below `20` distinct families, `30` thin explanations, `2` numerical Physics items flagged for missing units.
  - **Supabase:** Still on prior migration state (`0012_journey_auth` not applied live); untouched.
  - **Production email:** Local `locmem`/`console` backend only (`INR 0`).
  - **Browser:** Headless Chrome verified; manual real Safari refresh (`Cmd+Shift+R`) pending.


## Phase 48.4 Remaining Honest Gaps (29 December 2026)

- **Closed:** `24/50` weak chapters closed (**`50/50`** `>= 20` distinct families!); `30/30` thin explanations repaired (`0` left!); Physics non-stub families crossed `500+` (`478 → 562`).
- **Still open (honest production gaps):** `L3` Challenging **`1,129 / 3,000`** (`-1,871`), `L4` Advanced **`73 / 667`** (`-594`), `Diagnostic` **`134 / 1,000`**, `Retest` **`106 / 750`**, `Retention` **`100 / 750`**, `Mock reserve` **`479 / 1,000`**, `671` remaining heuristic warnings (`396` Bio / `272` Chem domain vocab, `2` valid dimensionless/vector Phy items, `1` valid short Bio stem), **`0` specialist-approved questions**, **`0` acquired historical PYQs**, Supabase untouched, production SMTP pending.


## Phase 48.5 Open Items (29 Dec 2026)
- Official NTA final answer keys: `0` acquired (`178` coaching keys parsed from NEET 2021 only; graphical marks on 2024/2025/2026/Re-NEET 2026 unverified).
- Rights status: `rights_verified=False` on all `9` owner-supplied PDFs (kept private/Git-ignored under `.audit/historical-papers/`).
- Format gap: Historical sample has `~24.1%` Match/Statement/AR vs `< 1%` in original bank (`18` original structured families added so far).
- Legacy upgrade test drift: `study.test_upgrade.Upgrade.test_0001_to_current` still expects `("0011_coaching", False)` instead of current `0013_private_preview`.
- PostgreSQL 17.12 suite was not re-run in this turn (run before any Supabase migration).


## Phase 48.7 + Phase 49 Open Items (29 Dec 2026)
- `study.test_graph.Knowledge.test_coverage_and_query_bound`: `20` queries vs `< 20` (`+1` real `AccountSecurity.preview_enabled` authz lookup from unified `resolve_workspace`).
- `study.test_upgrade.Upgrade.test_0001_to_current`: legacy hardcoded `("0011_coaching", False)` expectation predates `0012`/`0013`/`0014`.
- PostgreSQL 17.12 suite re-run & Supabase dev migration (`0012 → 0014`) pending.
- Production SMTP, specialist academic approval (`0` approved), official NTA final keys (`0` acquired), and local server `:8000` restart to pick up `0014` Python code (remember to restart `task-2538` cleanly!).

## Phase 50 Status Update (29 Dec 2026)
- **Resolved:** `study.test_graph.Knowledge.test_coverage_and_query_bound` (`20 → 17` queries) and `test_query_growth` (`35 == 35`), `study.test_upgrade.Upgrade.test_0001_to_current` (`0001 → 0014`), PostgreSQL `17.12` full suite (`364/364 OK`), portable `.audit/` runtime dependency (6 excerpt-free JSONs packaged in `intelligence/data/`), `study_importbatch.token` rowid `60` export bypass (`phase484wavev1000000000000000001` — SQLite left unmutated; note for future optional cleanup).
- **Still Open / Pending Owner Action:**
  - Live Supabase `orbit` upgrade (`study.0011_coaching → 0014_student_journey_v2`, `32 → 35` migrations) & academic pack import (awaiting explicit owner approval).
  - Live Render Free web service creation, secret entry, and live online URL E2E verification (`NOT ATTEMPTED`).
  - Brevo (or Resend) free HTTPS API key + verified sender email setup (Render Free blocks SMTP 25/465/587).
  - Real Safari/iOS WebKit hardware check.
  - Specialist academic approvals (`0` approved), official NTA final keys (`0` acquired), and external AI (`ORBIT_AI_MODE=off`, INR 0).
