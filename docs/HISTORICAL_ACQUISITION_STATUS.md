# Historical NEET / AIPMT Acquisition Status (Phase 5E.2)

**Verified metadata file:** `.audit/content-staging/json-packs/historical-exams-verified-metadata.json`  
**Staff dashboard URL:** `/historical/` (requires staff; students receive `403`)

## Current Verified Counts

| Asset | Count | Status |
|---|---:|---|
| Verified exam session metadata records (`2005–2026`) | **`33`** | Verified factual metadata only |
| Acquired authorized historical question papers | **`0`** | **Blocked — NTA prior permission required** |
| Acquired official / revised answer keys | **`0`** | **Blocked — NTA prior permission required** |
| Authentic historical PYQ records in DB | **`0`** | Zero fabricated PYQs |
| Official NEET UG 2027 syllabus | **Unpublished** | `nmc-2026-map2` remains provisional |

## Confirmed Rights Blockers

1. **NTA Copyright Policy (`https://neet.nta.nic.in/copyright-policy/`):** Verified live snapshot saved in Phase 5E requires prior proper permission before reproducing website material.
2. **NCERT textbooks / ePathshala:** Redistribution, ingestion, and AI processing remain blocked pending formal MoA.
3. **OpenStax 2e textbooks:** Verified `CC BY-NC-SA 4.0` **with explicit AI/LLM ingestion prohibition** — human reference only.
4. **TLS hygiene:** `nta.gov.in/copyrightpolicy` issuer cert issue in local Python was NOT bypassed.

## Boundary Enforcement

- No Orbit 10K or Phase 5E.1/5E.2 original draft is labeled as a PYQ.
- `exam_analytics.py` enforces `data_origin='synthetic'` separation and never generates fake historical frequency charts.
