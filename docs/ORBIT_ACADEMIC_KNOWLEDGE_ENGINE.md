# Orbit Academic Knowledge Engine (Phase 5D.3)

**Architecture principle:** Structured portable JSON (`v1.0`) for acquisition/interchange + Django/PostgreSQL/SQLite as canonical operational storage + zero-cost local hybrid retrieval (`offline/feature-hash/1/256` + native `pgvector 0.8.2`) + deterministic Python analytics + controlled AI tool contracts. **₹0 external API spend.**

## Key Components

- **Version-aware concept provenance (`intelligence/documents.py`):** Reused stable concepts (`ohm`, `mole`, `cell`) retain historical `concept.version == "demo-v1"` untouched. `Reviewed` document eligibility is governed by the concept's reviewed `SyllabusNode` placement inside an `Official`/`Provisional` syllabus (`version.pk != "demo-v1"`), recording both `concept_origin_version` and `syllabus_version` plus `reused_from_demo`.
- **Canonical JSON interchange (`intelligence/academic_schema.py`):** 11 versioned record types (`syllabus`, `concept`, `lesson`, `formula`, `misconception`, `question`, `historical_exam`, `answer_key`, `concept_relation`, `academic_source`, `historical_pattern_stats`) wrapped in SHA-256 checksummed envelopes.
- **Zero-cost bilingual & formula retrieval (`intelligence/providers.py`, `intelligence/retrieval.py`):** Controlled English/Hindi/Hinglish scientific synonym map (preserving `offline/feature-hash/1/256` identity and `test_qi` cosine thresholds), heading-aware lexical boost, and `search_formulas()`.
- **Historical pattern analytics (`intelligence/exam_analytics.py`):** Deterministic Python frequency/structure/co-occurrence analytics with mandatory `data_origin` guard (`synthetic` fixtures can never masquerade as real NEET trends).
- **Unified AI tool contract (`intelligence/academic_tools.py`):** 12 read-only owner-scoped interfaces delegating strictly to existing `study` & `intelligence` engines.
- **Interactive staff setup (`study/management/commands/setup_academic_staff.py`):** Least-privilege `content_uploader` (11 perms) & `academic_reviewer` (7 perms) setup using `getpass` and refusing student elevation.
- **Pending lesson ingestion (`intelligence/management/commands/ingest_pending_lessons.py`):** Batch CLI accepting only verified `lesson` JSON packs from `Original`/`AI candidate` sources (blocks OpenStax/NCERT/NTA/Demo), persisting strictly as `state="pending"`.

## Local Semantic Embedding Evaluation (No Large Downloads)

- **Current baseline:** `offline/feature-hash/1/256` (`9/10` exact top-1, `10/10` concept-level hit incl. Hindi `विद्युतधारा प्रतिरोध` on `36` docs / `124` chunks, `21.87 ms` avg latency, `18.3` SQL queries avg, **₹0**).
- **Optional future upgrade (NOT installed — requires owner approval):** `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0, `~90 MB`, `384`-dim) or `BAAI/bge-small-en-v1.5` (MIT, `~130 MB`, `384`-dim) via local ONNX/CPU runtime. Would require a new `ORBIT_AI_EMBEDDING` version + re-index + Supabase `vector(384)` migration rehearsal.
