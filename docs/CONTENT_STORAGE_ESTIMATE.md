# Content Storage & Scalability Estimate (Phase 5D.1)

Measured baselines from this repository (`pgvector 0.8.2`, SQLite `db.sqlite3`):
- Empty migrated schema (`54` tables, `32` migrations, `24` Demo rows): **`0.99 MB`** on SQLite.
- `nmc-2026.json` (`482` rows): **`~0.11 MB`** raw JSON.
- `neet-nmc-2026.pdf` (raw official syllabus): **`548 KB`**.
- Measured embedding size (`docs/AI_EVALUATION.md`):
  - JSONB sparse mock `256`-dim vector: **`~122 bytes` avg** (`1,032 bytes` for native `pgvector vector(256)` float32 + 8-byte header).

## Projected Footprint

| Asset | Planning Volume | Est. DB Size (text/JSONB) | Est. Native `vector(256)` | Notes |
| --- | ---: | ---: | ---: | --- |
| Full syllabus (`nmc-2026-map2` + revisions) | ~500–1,000 rows | ~0.5 MB | — | Tiny |
| Question bank + versions + review logs | 10,000 MCQs (~20K versions) | ~25–45 MB | — | Keep diagrams out of DB |
| Lesson documents + chunks | 500 docs (~5,000 chunks) | ~10–20 MB | ~5.2 MB | Text only; no bulky raw PDFs in PG |
| Backups (3 local rotating snapshots) | Local disk only | ~100–200 MB | — | Stored in ignored `backups/` (`0700`) |
| **Total DB estimate (no raw PDFs)** | **10K MCQs + 5K chunks** | **~36–66 MB** | **+5.2 MB** | **Fits comfortably inside Supabase Free `500 MB`** |

## Constraints & Strategy

- **Supabase Free limits (published reference, see `SUPABASE_SETUP.md`):** `500 MB` DB storage, `5 GB` egress, pauses after `1` inactive week, **no managed PITR**.
- **Rule:** Keep raw PDFs, large textbooks, and source archives **strictly on local ignored staging (`.audit/content-staging/`, mode `0700`)**, never inside PostgreSQL tables or Git. Sync only normalized syllabus rows, reviewed question records, chunks, and compact vectors to the cloud target.
- **Zero-cost embeddings:** Local `offline/feature-hash/1/256` costs **₹0** and requires zero external API quota.
