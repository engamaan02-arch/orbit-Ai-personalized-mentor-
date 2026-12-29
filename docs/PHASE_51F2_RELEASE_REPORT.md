# Phase 51F.2 — Production Release & Autonomous Acceptance Report

Date: 30 December 2026  
Expenditure: **INR 0** (offline deterministic engine; zero external AI API calls)  
Local SQLite & Live Supabase State: **`study.0015_mock_engine`** (`66` Supabase tables, `36` migrations, exact parity)  
Specialist-Approved Questions: **`0`** (never fabricated)  
Official NTA/CBSE Final Keys: **`0`** (`rights_verified=False` across all 18 local PDFs)

---

## 1. Record-Level Preservation Audit & Permanent Fail-Closed Test DB Guard

- **Bit-for-bit comparison** of personal `db.sqlite3` against `backups/pre-51b-20261230-012302-IST/db.sqlite3` (prior to Phase 51F.2 upgrade):
  - **`PROTECTED_MISMATCHES = 0`** across `auth_user` (`4`), `study_profile` (`1`), `study_accountsecurity` (`1`), `study_attempt` (`14`), `study_mistake` (`9`), `study_learningevent` (`9`), `study_concept` (`265`), `study_academicsource` (`18`), `study_syllabusversion` (`1`), `study_syllabusnode` (`467`), `study_dependency` (`14`), `intelligence_document` (`268`), `intelligence_chunk` (`1,416`), `intelligence_embedding` (`1,586`), `study_question` immutable fields (`11,518`), and `django_migrations` (`35`).
- **Permanent fail-closed guard implemented:** [config/test_guard.py](../config/test_guard.py) wired into `config/database.py` — refuses test execution if resolved DB is personal `db.sqlite3`, any `supabase.co`/`supabase.com`/`pooler.supabase.com` host, or `ORBIT_ENV=production`.
- **Guard regression tests:** `study.test_isolation_guard` — **`3 / 3 PASSED`** (`0.001 s`).

---

## 2. True 180-Answer Real Google Chrome E2E Acceptance

Executed against a **strictly isolated disposable SQLite DB** (`.audit/phase51f2/e2e_full_180.py` + `FAIL_CLOSED_GUARD_OK`) with synthetic QA accounts (`qa180_u1`, `qa180_u2`):

| Metric | Measured Result |
|---|---|
| Status | **`ALL_180_ANSWERS_VERIFIED`** |
| Total score (predetermined mix) | **`520 / 720`** (`140` correct, `40` wrong, `0` blank, `-40` negative marks) |
| Subject subtotals | **Physics `105 / 180`** · **Chemistry `130 / 180`** · **Biology `285 / 360`** |
| Persistent DB records | `180` `MockExamResponse`, `180` `Attempt`, `40` `Mistake`, `180` `LearningEvent` |
| Separate skipped + marked test | **`0 / 12`** (`3` blank, `1` marked for review) |
| JSON `/save/` latency (`180` calls) | `avg = 4.67 ms`, `p95 = 5.40 ms`, all `180` saves in **`0.86 s`** |
| Final submit latency (`180` Qs + side-effects) | **`191.6 ms`** |
| Driver + Chromium peak RSS | **`251.1 MB`** (comfortably under Render Free `512 MB`) |
| Total E2E wall time | **`7.03 s`** |
| Answer leakage / Timer / Idempotency / Authz | Zero leakage, timer persisted on refresh, double-submit idempotent, `qa180_u2` → **`403`** |

---

## 3. Decoupled Historical Intelligence & Autonomous Post-Mock Loop

- **Decoupled from PYQ playability (`playable_pyqs == 0`):** `intelligence/historical_learning.py` exposes `get_aggregate_format_distribution()` and `bounded_aggregate_weight(concept_id, cap=0.15)` (`authorized=False`, `historical_question_refs=[]`). Wired cleanly once (zero double-counting) into:
  - `study/diagnostics.py:select()` (`Preview` only)
  - `study/planner.py:candidates()` (`t["historical_meta"]`)
  - `study/journey_v2.py:build_master_roadmap_summary()` (`historical_intelligence`)
  - `study/mock_service.py` + `mocks/hub.html` (`historical_format_reference` + `full` mock concept tie-break)
- **Autonomous post-mock loop:** `finalize_mock_session()` creates `Attempt`, `Mistake` (`Unclassified`), `LearningEvent` (`mock_attempt`), concrete `proposed_plan_update` (`requires_student_confirmation=True`, `blocks`, `next_url`), and renders **"Start Recommended Activity →"** CTA directly on `/mocks/<uuid>/result/`. Verified in `study/test_phase51f1_feedback.py` that `study/engine.py:queue()` switches missed concept straight to fresh unseen **`Retest`**.

---

## 4. Multi-Mock Supply Expansion (`500` Strictly Vetted Biology Families)

- Audited `647` untouched `Guided` Biology families (`43` rejected for `<50`-char explanations, `1` rejected for `<35`-char stem, `0` exposed).
- **Double-pass idempotent promotion (`Pass 1 = 500`, `Pass 2 = 0`, `skipped_exposed = 0`)** applied to BOTH local `db.sqlite3` AND live Supabase (manifest: `.audit/phase51f2/bio_promotion_manifest_500.json`, preserving `original_purpose='Guided'` in `notes` JSON, `147` Guided Biology reserve families kept untouched!):
  - Distribution: `Practice +200`, `Retest +100`, `Retention +100`, `Diagnostic +100` (`57` Biology concepts).
- **Verified sustainable independent full-mock capacity (BOTH local SQLite & live Supabase):**
  - Physics: **`486` families (`10` mocks)**
  - Chemistry: **`485` families (`10` mocks)**
  - Biology: **`911` families (`10` mocks)**
  - **`10` consecutive fresh full-length mocks: `feasible=True`, `shortfalls={}`**

---

## 5. Controlled Production Migration (`study.0015_mock_engine`) & Security Verification

- **Fresh `0600` backups created BEFORE upgrade:**
  - `backups/pre-51f2-20261230-014238-IST/db.sqlite3` (`25,796,608 B`, `integrity_check=ok`)
  - `backups/pre-51f2-20261230-014238-IST/supabase_pre_51f2.json.gz` (`62` tables, `35` migrations, `35,164 B`)
- **Live Supabase migration plan:** Confirmed strictly `[('study', '0015_mock_engine', False)]` → applied via `orbit_migrator` → `66` tables, `36` migrations, `6` canonical blueprints seeded.
- **Exact minimal `orbit_runtime` grants verified live:**
  - `study_mockblueprint`: `SELECT` only
  - `study_mockexamitem`: `INSERT, SELECT` (no `UPDATE`/`DELETE`!)
  - `study_mockexamresponse`: `INSERT, SELECT, UPDATE` (no `DELETE`!)
  - `study_mockexamsession`: `INSERT, SELECT, UPDATE` (no `DELETE`!)
  - Sequences `USAGE, SELECT` granted only for the 3 runtime-inserted tables.
  - **6 / 6 forbidden ops `OK_DENIED`:** `INSERT_BLUEPRINT`, `DELETE_SESSION`, `UPDATE_ITEM`, `DELETE_ITEM`, `DELETE_RESPONSE`, `ALTER_SESSION`.
- **Existing live student records verified `EXACT_MATCH` vs pre-51F.2 backup:** `auth_user` (`5`), `study_profile` (`3`), `study_attempt` (`11`), `study_mistake` (`3`), `study_learningevent` (`11`).
- **Live `orbit_runtime` read-only `/mocks/` smoke check (user `11`):** **`200 OK`**, `has_10_mocks=True`, `has_provisional=True`, `has_0_verified_hist=True`.

---

## 6. Final Full Dual-Backend Regression Suites

| Backend | Result | Duration |
|---|---|---|
| `ruff check` (all edited/new files) | **PASSED** (`0` errors) | — |
| **SQLite (`study intelligence`)** | **`399 / 399 PASSED`** | `39.021 s` (`0` failed/errors/skipped) |
| **PostgreSQL `17.12` (`study intelligence`)** | **`399 / 399 PASSED`** | `51.494 s` (`0` failed/errors/skipped; PG cleanly stopped) |

---

## 7. Remaining Academic & Legal Blockers

- **Specialist approval:** `0` approved academic questions (`11,438` originals remain `Pending` in `Preview` only).
- **Historical rights & keys:** `0` official NTA/CBSE final keys; `rights_verified=False` across all `18` supplied PDFs (`0` playable PYQs, `0` complete eligible historical papers).
- **Phase 51B Part 2 remaining gaps** (unchanged across non-Biology/overall canonical concepts): `17` `zero_Diagnostic`, `38` `zero_Retest`, `72` `zero_Retention`, `40` `zero_Practice`, `228` thin explanations (`<40` chars), `268` current docs without an explicit `"worked example"` / `"solved example"` section heading.
- **Post-deploy live Render browser acceptance:** Pending owner `git commit` / `push` to Render.
