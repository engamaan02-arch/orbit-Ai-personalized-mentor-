# Phase 5A retrieval and grounding

## Staff service

Only ingest material with documented permission to import, retain and use in this workspace. Use the Django service in a reviewed staff operation. It accepts an authenticated actor, AcademicSource and Concept instances, a stable document code, title, filename and actual authorized bytes. No UI upload endpoint, remote fetch, browser scraping or storage bucket is involved.

Example for an **isolated seeded Demo database only** with an authorized staff actor already bound to `actor`.

```python
from intelligence.documents import ingest
from intelligence.retrieval import index_document
from study.models import AcademicSource, Concept

doc = ingest(
    actor,
    AcademicSource.objects.get(pk="orbit-demo"),
    Concept.objects.get(pk="ohm"),
    code="circuits-example",
    title="Synthetic circuits",
    filename="lesson.md",
    data=b"# Circuits\nVoltage equals current times resistance for an ohmic conductor.",
)
index_document(actor, doc)
```

Use the add_document permission to ingest and add_embedding to index. The demo source stays Demo. For structured reviewed material, supply the exact active reviewed SyllabusNode as resource, the corresponding source whose reference matches its resource link, and the authorized body separately. A URL alone cannot create a passage. The latest supported syllabus placement and all ancestors must pass Orbit's reviewed mapping rules. Source verification, check date, import, storage and redistribution flags, concept and syllabus must match. Only original, authorized material or NCERT categories may qualify. Verify the actual license and specialist qualifications separately.

Reviewed versions enter pending. A different active staff reviewer with review_document supplies `review(actor, doc, "approved", reason)` or "rejected". Use "revoked" on approval withdrawal. Approval requires live provenance. Retrieval requires the active academic policy, approved status and an independent decision with no revocation. A provisional year remains provisional. No AI approval path exists.

## Extraction and lineage

* UTF-8 .txt and .md, or signature-checked .pdf in a separate isolated-mode Python process. Up to 1 MiB, 50 PDF pages, 100,000 decoded characters and 300 unique chunks. The PDF worker uses a five-second CPU ceiling and eight-second parent timeout. Linux also bounds address space. Empty PDF pages trigger ocr_required, including intentional blanks. No OCR, active PDF content execution, link resolution or original file archive.
* Store normalized text, source and placement snapshot, title, subject, topic, stable concept ID, optional expiry, SHA-256 of input bytes, extraction/chunk policy and source-local version. Preserve Markdown heading paths, paragraph boundaries, PDF page and ordinal. Split long paragraphs near spaces around 600 characters, overlap 60 characters. Configurable size 100–1,200 and overlap 0 to one third. Exact duplicate passages keep their first location.
* Repeating the current body, metadata and policy returns its version. A changed successful import supersedes the previous version atomically, removes old vectors and requires fresh review for academic material. Failed extraction records only failure metadata on an inactive version and leaves the previous version unchanged. Invalid rights and oversized uploads stop before persistence. Withdraw unsafe old editions explicitly.
* Indexing processes at most eight passages per request. Resume by calling index_document again. Upsert only while the edition remains eligible. Identical hashes may reuse eligible vectors in the same workspace. Embeddings are keyed by chunk and full provider/model/version/dimension identity. Reindex after model changes. Older identities are never scored together.

## Retrieval

`retrieve(user, workspace, query, method="hybrid", limit=3, **filters)` accepts subject, topic, concept_id, source_id, code and version. It considers up to 100 newest documents and 512 ordered chunks, returns 1–8 results when available and suppresses duplicate text. Larger corpora can miss evidence outside that window. Authorization precedes ranking. Untrusted instruction patterns and changed text hashes are excluded.

The deterministic representation uses normalized signed token hashing and a small bilingual synonym list. At least half the distinct non-stopword query terms must overlap after alias normalization. Keyword score is the matched literal fraction. Semantic mode uses positive cosine over normalized vectors. Hybrid uses 0.6 times lexical plus 0.4 times cosine. Unindexed candidates can match lexically. Exact ties use lowest chunk ID. In tests "potential difference" matched "Voltage" with aliases where literal search returned nothing. These scores indicate overlap only. Hash collisions, incomplete synonyms, formula extraction and incidental matches limit quality. There is no trained semantic model or calibrated confidence.

Portable mode stores JSON numbers on both engines and ranks in Python. Optional PostgreSQL mode looks up the installed extension namespace and USAGE, schema-qualifies the type and cosine operator and casts eligible vectors for exact comparison. No extension migration, native vector column or approximate index. Phase 5A.1 verified this path with pgvector 0.8.2 on loopback and hosted development. Missing support on a vector query returns vector_unavailable. Test real exact-search parity and privileges before enabling.

## Answer contract

`answer(user, workspace, query, purpose="explain", language="Hinglish")` accepts a short question up to 500 characters. Prompt excerpt-1 separates task, context, requested schema and untrusted passages. The offline adapter selects the first ranked quote. The validator requires exactly one supplied citation and exact quote equality. Django derives title, provider, edition, version, page, heading and ordinal from that selection and rechecks authorization. Unknown IDs, extra fields and unsupported paraphrases fail closed. No match produces insufficient. Guidance labels are localized in English, Hindi or Hinglish. Quoted passages stay verbatim. Question drafting only displays an unapproved staff proposal. The question bank is unchanged.

## Phase 5A.1 · native boundary

The typed vector(256) insertion check runs only in a transaction-local temporary table. Durable intelligence_embedding.vector remains JSON on SQLite and JSONB on PostgreSQL. The pgvector backend performs an exact schema-qualified server-side cosine operation on casts of eligible persisted embeddings. It does not persist a second native vector column. Both 256 and 128 feature versions passed the integration path. Use ORBIT_AI_VECTOR=pgvector only on the verified host or an equivalent disposable lab, with offline activation separately controlled. ORM access is limited to permitted source versions before scoring. The extension requires schema USAGE only. Do not expose extension or application schemas through the Data API.

## Phase 5A.3 · synthetic Groq evaluation

One synthetic circuit passage and an unrelated paragraph were ingested in an isolated test database. Local 256-feature encoding and the exact native operator selected the correct passage. The existing context builder ran locally. Only the known synthetic query and quote with citation alias C1 or a fixed synthetic instruction were allowed on the wire. The first English ground-truth comparison failed. No response was shown as evidence. The separate fifth request asked for a Hinglish explanation alongside an exact source quote. Its voltage, unit and language markers, exact quote, alias and remapped chunk ID passed. The additional explanation is discarded before returning the cited quote. An exact quote is evidence of provenance. It does not establish factual correctness of free-form explanations.

The native integration retains JSONB vector persistence with server-side native casts. No new schema changes. No approved real corpus or remote embedding activation.
