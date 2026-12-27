# Phase 5D.1 Handoff — Official Syllabus & Content Acquisition

**Date:** 28 December 2026  
**Status:** Source research, staging setup, machine-readable manifests, and disposable dual-backend syllabus import rehearsals **complete**. **Zero persistent DB imports, zero academic approvals, zero external AI calls, ₹0 spend, zero commits/pushes.**

## Content Pipeline State (Strict Distinction)

| Stage | Count | Details |
| --- | ---: | --- |
| **Discovered** | 6 source categories | NMC 2026, NCERT (blocked), NTA PYQ archive (rights pending), OpenStax (check per-book license), PhET (CC BY-NC link-only), Orbit Original |
| **Downloaded / Staged locally** | 1 PDF + 1 syllabus JSON + 9 draft CSV | `.audit/content-staging/` (`0700`, ignored by Git): `neet-nmc-2026.pdf` (`SHA-256` verified), `nmc-2026.json` (`482` rows), `diagnostic_candidates_9_unreviewed.csv` |
| **Rehearsed (disposable only)** | `nmc-2026-map2` | Passed on `:memory:` SQLite & PG 17.12 (`3` subjects, `50` units, `50` chapters, `99` topics, `265` concepts, `14` edges, `ohm`/`mole`/`cell` reused, idempotent, `Reviewed` scope empty) |
| **Imported into persistent DBs** | **0** | Both `db.sqlite3` & Supabase dev stay at `32` migrations / `54` tables / `24` Demo Qs only |
| **Independently Reviewed / Approved** | **0 / 0** | Zero approved questions, zero approved lesson docs, zero reviewed edges |

## Key Findings

1. **NEET UG 2027 official syllabus:** **NOT yet published** as of 28 Dec 2026. `nmc-2026-map2` (`2025-12-22`, SHA-256 `39dbf788...`) remains **provisional**.
2. **NCERT textbooks:** Strictly **BLOCKED for ingestion/redistribution** under official NCERT terms (personal reading only; formal MoA required even for website hosting/packages).
3. **OpenStax / PhET:** Verify exact per-book edition license (CC BY 4.0 vs CC BY-NC-SA) for OpenStax; PhET is CC BY-NC 4.0 link-only.
4. **9 existing pilot drafts:** Passed `study.imports.preview()` in-memory (`0` errors, `9` unverified-source warnings). **24** remaining P0 slots in `examples/retention_acquisition.csv` still unwritten.
5. **Personal DB accounts:** `0` staff/reviewer accounts — see [ACADEMIC_REVIEW_WORKFLOW.md](ACADEMIC_REVIEW_WORKFLOW.md) for manual least-privilege setup commands.

## Next Step: Phase 5D.2 (Requires Owner Direction)

1. Owner creates separate `content_uploader` and `academic_reviewer` accounts on personal SQLite.
2. Owner explicitly authorizes importing `nmc-2026-map2` as a **provisional draft** syllabus into persistent DB(s) (optional backup first).
3. Author/supply **3–6 original P0 lesson docs** (`ohm`, `mole`, `cell` + adjacent) & complete the **24 missing P0 question families** + **3 learning resources**, then independently review (`uploader != reviewer`).
