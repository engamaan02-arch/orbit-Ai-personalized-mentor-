# Orbit NEET 2027 — Phase 48.7 Unified Workspace & Foundation Report

**Date:** 29 December 2026  
**Migration:** `study.0014_student_journey_v2` (`34 → 35` migrations, `61 → 63` tables)  
**Backup:** `backups/pre-487-20261229-213426-IST/db.sqlite3` (`0600`)  
**Personal `db.sqlite3` SHA-256:** `6af92a6e09879f1047ac0acb51ff2300c504e8fe67531c7ed91b83e9d6f52218` (`integrity_check: ok`, `fk_check: []`, `14` Areeba attempts preserved, `preview_enabled=1` on `user_id=2`, `is_staff=False`)

## Root Cause Fixed — Single Authoritative Workspace Resolver
Previously, `/brain/` silently clamped `Preview` to `Demo` (`ws in ("Demo", "Reviewed")`), `/mentor/` blocked `Preview`, and `views.py`/`map_views.py`/`diagnostic_views.py`/`planner_views.py` each read session keys inconsistently.

**Fix:** Implemented `study/workspace_resolver.py` (`resolve_workspace()` + `workspace_context()` context processor), memoized per request (`_orbit_workspace`, `_orbit_can_preview`, `_orbit_running_diag`), wired into:
- `study/views.py` (`Overview`, `Practice`, `Review`, `Progress`, `Learning`, `Revise`)
- `study/map_views.py` (`Learn`)
- `study/diagnostic_views.py` (`Diagnostics` / `Mock Tests`)
- `study/planner_views.py` (`Planner`)
- `study/journey_views.py` (all onboarding steps & `/baseline/`)
- `intelligence/brain_views.py` (`AI Tutor` — now exposes ALL **`265`** canonical concepts in `Preview`!)
- `intelligence/mentor_views.py` & `intelligence/mentor_context.py` (`AI Mentor` — now supports `Preview`!)

## Verified Live Baseline
- **`11,518`** total question rows · **`11,438`** substantive Pending (`Physics: 2,751 / 582 fam`, `Chemistry: 2,767 / 723 fam`, `Biology: 5,920 / 1,058 fam`, **`2,363`** distinct families) · **`0`** approved · **`24`** demo · **`56`** stubs.
- **`50`** canonical chapters / **`50`** units / **`99`** topics / **`265`** concepts (`nmc-2026-map2`).
- **`268`** draft docs · **`1,416`** chunks · **`1,586`** embeddings.
- **Historical corpus:** `18` PDFs, `17` distinct sessions, `14` calendar years (`2012–2026` excl. `2014`), **`2,959 / 3,080`** extracted (`96.1%`), **`1,623`** mapped (`54.8%`), **`229 / 265`** concepts observed, `1,736` compilation/coaching keys, **`0`** official NTA/CBSE final keys, `rights_verified=False`.
