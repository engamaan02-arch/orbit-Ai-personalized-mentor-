# Phase 5D.2 Handoff — Actual Academic Knowledge Base Population

**Date:** 28 December 2026  
**Status:** **Personal SQLite populated with provisional syllabus + academic sources + 78 Pending original draft questions.** **21 original lesson docs, 94 chunks, 94 local 256-dim embeddings, 3 OpenStax 2e reference chapters (AI-excluded), and 4 consolidated reviewer packets staged locally.** **Zero academic approvals, zero external AI calls, zero persistent Supabase writes, ₹0 spend, zero commits/pushes.**

## Personal SQLite State (`db.sqlite3`, mode `0600`)

- **Pre-5D.2 backup:** `backups/pre-5d2-20261228-015042-IST/db.sqlite3` (`991,232` bytes, SHA-256 `dcf2244533750fc7117cf76432d5bea016b1867e06c51555c4403df384791b4d`, integrity `ok`, `0` FK errors).
- **Post-5D.2 size:** `1,323,008` bytes (`PRAGMA integrity_check = ok`, `0` FK errors, `32` migrations, `54` tables).
- **Historical preservation:** **EXACT SHA-256 MATCH** on `auth_user` (2), `auth_permission` (196), `django_content_type` (48), `django_migrations` (32), `django_session` (3), `intelligence_mentorsession` (1), `study_attempt` (5), `study_mistake` (2), `study_profile` (1), `study_question[state='Demo']` (24), and reused `ohm`/`mole`/`cell` (`version='demo-v1'`).
- **Syllabus imported (idempotent):** `nmc-2026-map2` (**provisional 2026**, NOT official 2027) — `3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts, `14` candidate edges (`0` reviewed).
- **Academic sources registered:** `9` total (`orbit-demo` + `orbit-original-drafts`, `pilot-candidates`, `nmc-ugmeb-2026`, `ncert-class-11-12`, `nta-neet-pyq`, `openstax-physics-2e`, `openstax-chemistry-2e`, `openstax-biology-2e`). **All unverified (`verified=False`); NCERT/NTA/NMC/OpenStax have `can_import=False`.**
- **Questions in DB:** `102` total — `24` Demo (untouched) + **`78` Pending** (`authoring='AI'`, NOT PYQs) + **`0` Approved**.
  - **Distinct Pending families (all):** **`71`** (`23` Physics, `25` Chemistry, `23` Biology).
  - **P0 pilot (`ohm`, `mole`, `cell`):** **`42` Pending questions / `35` distinct independent families** (`ohm`: 11, `mole`: 13, `cell`: 11). **7** conceptually overlapping items from `examples/diagnostic_candidates.csv` honestly share parent starter-pack family IDs.
  - **Priority chapter expansion:** **`36` Pending questions** (`12` Physics, `12` Chemistry, `12` Biology across Units `p1–p4, p12`, `c1–c4, c6`, `b3–b5`).
- **Personal `Document` / `Chunk` / `Embedding` rows:** `0` — personal DB has **`0` staff/reviewer accounts** (student account NOT elevated, no password created silently). All `21` docs, `94` chunks, and `94` real local embeddings are staged in `.audit/content-staging/` and verified end-to-end on a disposable copy of the backup.

## Verified OpenStax 2e Licensing (Critical Finding)

Live official preface HTML snapshots saved in `.audit/content-staging/raw/openstax/` (`0600`):
- **College Physics 2e** (`SHA-256 cc5769e5...`): **CC BY-NC-SA 4.0**
- **Chemistry 2e** (`SHA-256 8029ef2b...`): **CC BY-NC-SA 4.0**
- **Biology 2e** (`SHA-256 67b32148...`): **CC BY-NC-SA 4.0**
- **AI/LLM clause (all 3):** Prohibits training LLMs or **ingestion into generative AI offerings without prior written permission**.
- **Action taken:** Downloaded 3 targeted chapters (`§20.2`, `§3.1`, `§4.3`, `2.27 MB` total including preface snapshots) strictly to `.audit/content-staging/raw/openstax/reference-only/` marked **`EXCLUDED_HUMAN_REFERENCE_ONLY`**. **Zero OpenStax text was ingested into RAG/chunks/embeddings.** All `21` lesson docs are 100% original Orbit drafts.

## Consolidated Review Packets (Ignored, Mode `0600`)

- `.audit/content-staging/review-packets/questions-78-review-packet.csv`
- `.audit/content-staging/review-packets/lessons-21-review-packet.json`
- `.audit/content-staging/review-packets/prerequisite-edges-14-review-packet.csv`
- `.audit/content-staging/review-packets/hindi-hinglish-terminology-qa.csv`
- `.audit/content-staging/manifests/content-manifest-5d2.json` & `checksums.json` (`54` staged files)
- Updated live matrix: [ACADEMIC_COVERAGE.csv](ACADEMIC_COVERAGE.csv) (`265` rows)

## Critical Architectural Finding for Phase 5D.3

Reused concepts `ohm`, `mole`, and `cell` retain `concept.version == "demo-v1"` after `syllabus.load(..., reuse=yes)`. `intelligence.documents.provenance()` strictly blocks `Reviewed` documents attached to `concept.version == "demo-v1"`. In our disposable end-to-end RAG check, **15/15 non-`demo-v1` chapter docs** (`46` chunks, `46` embeddings) passed ingest → dual review → index → hybrid retrieval cleanly, while the `6` P0 docs attached to `ohm`/`mole`/`cell` were correctly blocked (`skipped_demo_v1_concept_version: 6`). Before approving P0 `Reviewed` lesson docs in Phase 5D.3, decide on a clean Reviewed-version concept promotion or new concept code policy (never mutate `demo-v1` silently).

## Next Step: Phase 5D.3

1. Owner creates separate `content_uploader` and `academic_reviewer` accounts (see [ACADEMIC_REVIEW_WORKFLOW.md](ACADEMIC_REVIEW_WORKFLOW.md)).
2. Resolve `demo-v1` concept version promotion for `ohm`/`mole`/`cell` Reviewed lesson docs.
3. Independent specialist reviews the `4` packets above (`questions-78`, `lessons-21`, `prerequisite-edges-14`, `hindi-hinglish-terminology-qa`).
4. Ingest the `21` original lesson docs into personal DB via staff uploader & generate local embeddings after independent approval.
5. Re-verify official NEET UG 2027 syllabus once NMC/NTA publishes it.
