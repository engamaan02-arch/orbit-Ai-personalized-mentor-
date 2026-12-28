# Phase 5E.1 academic correctness audit

## Baseline

Phase 5E engineering had 58 incomplete staged document provenance snapshots, invalid tool service calls, historical key collisions, overlapping chronological holdouts and an unchanged vector version after changing its encoding vocabulary. The prior independent audit is the starting point. The personal database remains the protected 32-migration, 54-table database. No persistent writes were authorized.

## Corrections and evidence

|Finding|Correction|Boundary|
|---|---|---|
|58 pending source snapshots lacked canonical fields|Atomic `ingest_pending_lessons --prepare-review` explicitly reissues a staged source through ordinary canonical ingestion after source rights and reviewed syllabus placement are valid. Original document becomes historical only when a replacement succeeds.|No automatic provenance rewrite, source reclassification, academic approval or persistent reissue. A disposable regression rejects the incomplete version, creates a new pending version and requires separate reviewer action.|
|Old canonical document snapshots became inaccessible with added provenance fields|Exact legacy full canonical shape is recognized for non-reused concepts. Partial staging snapshots remain refused.|Current source permissions, placement, version and review are still rechecked.|
|Missing mistakes relation and nonexistent revision queue|Use Mistake origin relations with owner/workspace and valid submitted attempts, and revision.plan. Only sanitized revision summaries returned.|Tools refuse when an assessment is open.|
|Reviewed prerequisite graph API mismatch|Use reviewed Graph constructor and prerequisites traversal with live reviewed mapping. Draft edges do not become authoritative.|Review of 14 candidate edges remains pending.|
|Mock summary merged workspaces and ordinary practice|Count valid submitted assessment purposes in the requested workspace.|No keys returned. Published PYQ lookup uses existing approval, source, reviewed syllabus and diagnostic gates.|
|Formula lookup returned non-formula passages if no formula|Return formula hits only.|Local lexical/formula marker heuristic, no verified explanation quality guarantee.|
|Premise correction triggered from a single anchor word|Require a supporting relation phrase before static correction.|Limited deterministic patterns only. No new generative provider use.|
|Mentor omitted reused demo-origin concepts from Reviewed selection|Use actual reviewed catalog scope.|Provisional, unreviewed mapping stays unavailable.|
|Historical keys collapsed across paper codes/languages|Explicit scoped key identity, later authoritative revision precedence, conflicting ties refused, pending/provisional unscored, dropped marks explicit.|Legacy synthetic/unscoped records supported. Real acquisition requires source, paper and language identity.|
|Historical frequency summed key revisions, synthetic and real could mix|Resolve effective versions, refuse mixed synthetic origins; cancelled sessions excluded, dropped occurrences separated from scored counts. Acquired question counts require authorized origin and canonical question identity.|No actual papers or keys acquired; canonical translation/booklet links still need human evidence.|
|Cross-year identical variants were separated by exam ID|Use normalized stem/options without exam ID, keep occurrence history.|Translation/paraphrase identity requires independently substantiated links.|
|Train/test overlap and family leakage|Strict later holdout, known fingerprint/family overlap excluded, uniform baseline uses training vocabulary only.|No historical predictive validity demonstrated.|
|Status filter used absent CSV field and placeholder count inflated original questions|Use lifecycle status and exclude gap codes from authored counts.|Metadata registry remains 33 previously recorded sessions; 2004 leads separate.|
|Embedding vocabulary changed without version change|Versioned identities `offline/feature-hash/1-alias2/256` and `2-alias2/128`.|170 historical personal embeddings preserved. Reindex only eligible reviewed documents separately after upgrade.|
|Stub publication and generated variants could be treated as independent|Existing approval and inventory guards exclude gap codes and enforce Guided-only for the Orbit 10K source. Family retained unchanged.|No mastery evidence from Guided. No independent question status granted.|
|PostgreSQL export used unspecified physical row order|Stable primary-key ordering in export and grade history.|No change to owner permissions or historic records.|

Optional section scorer requires explicit session marking/attempt rules; excess responses return a rule-required state. Tests use synthetic fixtures. No generic historical rule is assumed from current NEET rules. Subject-specific factual correctness, historically authoritative permissions and independent review remain academic blockers. User-facing student RAG still filters approved live documents only.

A later acceptance must resolve permissions and mappings, create reviewed canonical document revisions and re-embed approved content. Real multilingual cross-paper equivalence, empirical difficulty and historical trend conclusions await authorized source acquisition.
