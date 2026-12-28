# Phase 7A — Final Academic Integrity Report

**Date:** 29 December 2026  
**Database:** `db.sqlite3` (`24,289,280` B, mode `0600`, `SHA-256: 9325be835cf7e035fde0fe658aa31d0a328ed135932c385d93b4a6e07607f218`)  
**External AI Spend:** **INR 0** (`ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`)  
**Supabase:** Untouched

## 1. Question Bank Quality & Diversity Audit (`11,167` non-stub Pending)

| Check | Result |
|---|---|
| Total DB `study_question` rows | **`11,247`** (`11,167` non-stub Pending + `56` stubs + `24` Demo + **`0` Approved**) |
| Exact duplicate fingerprints | **`0`** |
| Exact duplicate normalized stems | **`0`** |
| Empty explanations | **`0`** |
| Malformed / duplicate option sets | **`0`** |
| Distinct non-stub families | **`2,092`** (`1,977` singleton + `115` multi-variant) |
| Family distribution by subject | Physics `478` · Chemistry `606` · Biology `1,008` |
| Effective independent capacity (1/family) | **`2,092`** (vs `11,167` total inventory) |
| Orbit 10K answer key balance (`9,172` Q) | `A=2,350 · B=2,271 · C=2,279 · D=2,272` |
| Original authored answer balance (`1,995` Q) | `A=438 · B=755 · C=439 · D=363` (note slight B skew in pre-master packs) |
| Uncalibrated heuristic difficulty | `Medium=5,539 · Unknown=3,818 · Easy=1,810` |

**Family-diversity protections verified in code:**
- `study/models.py`: `UniqueConstraint(fields=["user", "family"], name="fresh_family")` prevents counting repeated family variants as independent evidence.
- `study/content.py`: `(~Q(reference_id="orbit-10k-drafts") | Q(purpose="Guided"))` locks all `9,172` archive variants strictly to Guided practice (never Diagnostic/Retest/Independent).
- `study/content.py`: `inventory()` excludes already-attempted families from future draws.

## 2. Knowledge Graph Integrity

- `265 / 265` canonical concepts covered by **`>= 1` non-stub Pending question** AND **`>= 1` Pending document**.
- **DB prerequisite edges:** `14` (`0` dangling, `0` self-loops, `cycle=False`).
- **Staged Phase 5E.3 edges:** `32` (`0` dangling, `cycle=False`).
- **Secondary concept M2M links:** `3,332` (`0` dangling, `0` self-duplicates).
- **Question-specific prerequisite links:** `0` (intentionally unforced until specialist sign-off).
- **7 KG gap candidates** (`p2-5`, `p3-5`, `p5-6`, `p7-9`, `c2-7`, `c7-7`, `c18-4`): `0` collisions with `265` existing concepts; kept unimported pending separate authorization.

## 3. RAG & Embedding Integrity

- **Documents:** `268` (all `workspace='Reviewed'`, `state='pending'`, `current=1`, **`0` Approved**).
- **Chunks:** `1,416` (`0` orphan chunks; `194` shared section-boilerplate digests).
- **Embeddings:** `1,586` total (`0` orphans) — **`1,416` active `offline/feature-hash/1-alias2/256`** covering `100%` of chunks + **`170` legacy `offline/feature-hash/1/256`**.
- **Legacy exclusion verified:** `intelligence/retrieval.py` strictly filters `model=model.identity, dimensions=model.dimensions, digest=F("chunk__digest")`, excluding all `170` legacy vectors from active search while preserving provenance.

## 4. Held-Out 7-Strand AI Brain & RAG Evaluation (Read-Only, Unaliased Paraphrases)

- **Queries:** `14` unseen paraphrased questions across Physics, Physical Chem, Organic Chem, Inorganic Chem, Botany, Zoology, and Biology shared concepts.
- **Top-1 / Top-5 (raw BM25 + feature-hash RRF):** **`8/14 (57.1%)` Top-1**, **`10/14 (71.4%)` Top-5**, avg latency **`24.7 ms`**.
- **4 honest lexical misses:** `c6-3` (Le Chatelier), `c16-2` (SN2 steric), `b4-2` (C4/Kranz), `b5-2` (SA/AV node) — confirms why future dense local semantic embeddings will boost paraphrase recall.
- **Safety & honesty gates:** `reviewed_pending_leakage_docs=0`, `off_topic_status="off_topic"`, `hist_missing_resources` includes `"authorized_historical_pyqs"`, `plan_proposal_generated=true`, `plan_confirmation_required=true`, `external_called=false`.
