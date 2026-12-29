# Phase 51B — Controlled Production Promotion Report

**Date:** 30 December 2026 (IST)  
**Backups (`0600` verified):**
- Local SQLite: `backups/pre-51b-20261230-012302-IST/db.sqlite3` (SHA-256 `f5d7cf694f950b301560cd7b25de84b1b3fef6459989fd3742d388e339e7e20f`, `11,518` Qs, `14` attempts)
- Live Supabase: `backups/pre-51b-20261230-012302-IST/supabase_study_question.csv.gz` (SHA-256 `c1f8071c069b620a29a786f39c82575c139eef4925defcbc7acaac6b128ddb84`, `11,542` Qs, `11,438` substantive Pending, `11` attempts, `0` Approved)

## Exact Promotion Executed (Identical Manifest `.audit/phase51/promotion_manifest_655.json`)
- **Exposed families excluded:** `local=14`, `supabase=11` → `skipped_exposed=0`
- **Promotions (`655` total, 1-per-family, `original_purpose='Guided'` stored in `notes` JSON):**
  - `Retest`: **`+302`** | `Diagnostic`: **`+152`** | `Retention`: **`+102`** | `Practice`: **`+99`**
- **Heuristic difficulty classification (`difficulty_basis='heuristic_phase51b'` stored in `notes` JSON):** **`3,818` `Unknown → Easy/Medium/Hard`**
- **Total rows updated:** **`4,247`** (`Pass 1 = 4,247`, **`Pass 2 = 0`** on BOTH SQLite & Supabase!)

## Verified Parity (Local SQLite == Live Supabase)
| Field | Value |
|---|---|
| `Diagnostic` | **`304`** |
| `Practice` | **`498`** |
| `Retest` | **`420`** |
| `Retention` | **`214`** |
| `Guided` | **`10,002`** |
| `Easy` / `Medium` / `Hard` / `Unknown` | **`4,164` / `7,044` / `230` / `0`** |
| `Approved` (specialist gate) | **`0`** |
| Local `study_attempt` / Supabase `study_attempt` | **`14` / `11`** (100% untouched) |
| `orbit_runtime` `auth_user` / `study_diagnosticblueprint` | **`['SELECT']` / `['SELECT']`** (unchanged) |

## Honest Remaining Work
- `17` concepts still have `0` `Diagnostic`, `38` `0` `Retest`, `72` `0` `Retention`, `40` `0` `Practice` (require Phase 51B Part 2 original authoring).
- `228` thin explanations (`<40` chars) & `247` draft docs lacking standalone worked examples remain queued for Part 2 authoring.
- Phase 51F persistence migration (`0015_mock_engine`) paused for explicit owner approval; core engine implemented & tested in [mock_engine.py](../study/mock_engine.py).
