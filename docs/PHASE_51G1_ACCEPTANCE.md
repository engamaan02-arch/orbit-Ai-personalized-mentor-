# Phase 51G.1 — Historical PYQ Integration Acceptance Report

Date: 30 December 2026  
Expenditure: INR 0 (offline deterministic engine; zero external AI API calls)  
Schema Migrations Added: **0**  
Database Mutations: **0** (all persistent verification read-only)

---

## Executive Acceptance Split (Strict Honesty)

| Dimension | Status | Evidence |
|---|---|---|
| **Engine implemented** | **VERIFIED** | `intelligence/pyq_engine.py` — strict `min_completeness_ratio=1.0`, `missing_options`, `missing_diagrams`, `dropped` (+4 bonus) & `accepted_keys` (multi-correct) scoring, booklet dedup, held-out session barrier, 10-step anti-memorization progression, bounded planner weight (`<= 0.15`). |
| **Application integration verified** | **VERIFIED** | Wired into `/pyq/` (`intelligence/pyq_views.py` + `intelligence/templates/pyq/index.html`), `/practice/` (`study/views.py` + `study/templates/home.html`), `/map/<ver>/<concept>/` (`study/map_views.py` + `study/templates/map/detail.html`), `/brain/` (`intelligence/brain.py` + `intelligence/templates/brain.html`), and `/historical/` (`intelligence/templates/historical/dashboard.html`). |
| **Playable historical Q count** | **`0`** | Live Supabase `study_question` with `reference.category in ('Historical', 'PYQ', 'Official paper')` = **`0`**. Local owner PDFs remain strictly `analytics_only` (`rights_verified=False`, `0` official final keys). |
| **Complete eligible historical paper count** | **`0`** | Strict `100%` completeness gate rejects `95%` (`19/20`), missing options, missing diagrams, unverified keys, and unverified rights; labels partial sets `"Partial historical practice (not a complete authentic exam)"`. |
| **Live Supabase read-only check** | **VERIFIED** | Pure read-only `RequestFactory` run via `orbit_runtime`: ungranted `user 1` → `403 PermissionDenied`; authorized Preview `user 11` → `200` on `/pyq/`, `/pyq/?concept=ohm`, `/practice/`, `/historical/` showing `0 playable · 0 complete verified papers`. |
| **Live browser acceptance on Render** | **NOT ATTEMPTED** | Changes are uncommitted locally; run live browser check after owner commits, pushes, and Render finishes deploying. |
| **Remaining academic & rights blockers** | **OPEN** | See blocker matrix below. **Do NOT mark the PYQ system fully operational for real student PYQ play until rights & official final keys are verified.** |

---

## Integration Audit Matrix

| Module / Route | `pyq_engine` Call Site | Verified Behavior |
|---|---|---|
| `GET /pyq/` (`config/urls.py` → `intelligence/pyq_views.py`) | `select_pyq_practice`, `next_progression_stage`, `bounded_planner_historical_weight` | `403` for ungranted non-staff; `200` for staff / Preview; filters by `subject`, `concept`, `year`, `mode`; honestly shows `0 playable · 0 complete verified papers` when ineligible. |
| `GET /practice/` (`study/views.py` → `study/templates/home.html`) | `_safe_pyq_status()` → `select_pyq_practice(..., limit=1)` | Only runs for active staff / Preview users; renders `PYQ Explorer (N playable) →` link without changing `Demo`/`Reviewed` isolation. |
| `GET /map/<ver>/<concept>/` (`study/map_views.py` → `study/templates/map/detail.html`) | `next_progression_stage`, `bounded_planner_historical_weight` | In `Preview`, renders 10-step progression stage, bounded weight (cap `<= 0.15`), and direct `/pyq/?concept=<id>` link. |
| `POST /brain/` (`intelligence/brain.py` → `intelligence/templates/brain.html`) | `next_progression_stage`, `bounded_planner_historical_weight` | Attaches `result["pyq_intelligence"]` whenever a target concept is resolved; renders progression stage, weight, and `/pyq/?concept=<id>` link. |
| `GET /historical/` (`intelligence/templates/historical/dashboard.html`) | Direct link to `/pyq/` | Keeps historical aggregate stats separate from playable practice; adds `PYQ Practice & Eligibility →` navigation button. |
| Adaptive diagnostics / Study planner / Revision / Master roadmap / Mock Tests | Indirect via `pyq_intelligence` contract | `bounded_planner_historical_weight()` is verified decision-sensitive (`obs=10` > `obs=0`, strictly `<= 0.15`, never zeroes low-freq concepts). **Full runtime wiring of `pyq_weight` directly into `planner.py` / `journey_v2.py` / `mock_engine.py` remains deferred** until real playable PYQs exist (`0` playable today). |

---

## Automated Verification Results

| Check | Result | Duration / Notes |
|---|---|---|
| `ruff check` (all 7 edited files) | **PASSED** (`0` issues) | `config/urls.py`, `intelligence/brain.py`, `intelligence/pyq_engine.py`, `intelligence/pyq_views.py`, `intelligence/test_phase51g.py`, `study/map_views.py`, `study/views.py` |
| `manage.py check` | **PASSED** (`0` issues) | SQLite offline mode |
| **Full SQLite suite (`study intelligence`)** | **`391 / 391 PASSED`** | `38.404 s` (`0` failed, `0` errors, `0` skipped), incl. `test_11_strict_100pct_gate_dropped_and_multiple_correct_and_real_views` |
| **Full PostgreSQL `17.12` suite (`study intelligence`)** | **`391 / 391 PASSED`** | `50.742 s` (`0` failed, `0` errors, `0` skipped); embedded PG stopped cleanly after run |
| **Live Supabase read-only check (`orbit_runtime`)** | **PASSED** (`0` writes) | `u1=/pyq/` `403`, `u11=/pyq/` `200` (`0 playable`, `0 complete verified papers`, `analytics-only`), `u11=/pyq/?concept=ohm` `200` (progression + weight), `u11=/practice/` `200` (`PYQ Explorer (0 playable)`), `u11=/historical/` `200` (`/pyq/` link), `hist_q_rows=0`, `approved_q_rows=0` |

### Key Verified Guardrails in `test_11`
- `19/20` (`95%`) rejected from complete exam mode with label `"Partial historical practice (not a complete authentic exam)"`.
- Missing diagram-dependent record rejected (`missing_diagrams=1`).
- Official `dropped` question awards `+4` bonus even when blank; official `accepted_keys=[0, 2]` accepts option `2` as correct (`total_score=8`).
- `/pyq/` returns `403` without `preview_enabled`, `200` with `preview_enabled`, and displays verified provenance when fixture qualifies.
- Bounded historical weight shifts measurably (`obs=10` > `obs=0`) while staying strictly `<= 0.15`.

---

## Official Source & Rights Status (Zero Fabrication)

- Official NTA/CBSE public portals identified (`nta.ac.in`, `exams.nta.ac.in/NEET`, `neet.nta.nic.in`) for recent NEET UG final/revised answer keys.
- **Zero automated scraping, zero access-control bypass, zero fabricated keys, zero fake `rights_verified=True`.**
- Local owner-supplied corpus remains unchanged (`18` PDFs, `17` sessions, `14` years, `2,959 / 3,080` extracted = `96.1%`, `1,736` compilation/coaching keys, **`0` official final keys**, `rights_verified=False`).

---

## Remaining Academic & Engineering Blockers

1. **Rights & official final keys:** `0` verified official NTA/CBSE final keys; `rights_verified=False` across all `18` supplied PDFs → `0` playable historical Qs, `0` complete eligible papers.
2. **Specialist review:** `0` independently approved academic questions (all `11,438` substantive originals remain `Pending` in `Preview` only).
3. **Remaining content gaps (from Phase 51B):** `17` concepts with `0` Diagnostic, `38` with `0` Retest, `72` with `0` Retention, `40` with `0` Practice; `228` thin explanations (`<40` chars); `247` draft docs lacking worked examples.
4. **Deferred DB schema:** `0015_mock_engine` persistence migration remains paused pending explicit owner authorization.
5. **Post-deploy live browser check:** Pending owner `git commit` / `push` to Render.
