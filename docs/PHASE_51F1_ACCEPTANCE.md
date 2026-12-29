# Phase 51F.1 — Production Mock Examination Experience Acceptance Report

Date: 30 December 2026  
Expenditure: **INR 0** (offline deterministic engine; zero external AI API calls)  
Migration Generated (NOT applied to persistent DBs): **`study.0015_mock_engine`** (4 additive tables)  
Personal `db.sqlite3` State: **`study.0014_student_journey_v2`** (verified `11,518` Qs, `14` attempts, `PRAGMA integrity_check=ok`, `fk_check=[]`)  
Live Supabase State: **UNTOUCHED** (`study.0014_student_journey_v2`, awaiting owner migration & grant approval)

---

## 1. Official Exam Pattern Verification (`search_web`)

- **NEET (UG) 2027 Information Bulletin:** **NOT yet published** on `nta.ac.in` / `neet.nta.nic.in`.
- **Latest published NTA pattern (labeled `Provisional` for 2027):** `180` compulsory MCQs (`45` Physics, `45` Chemistry, `90` Biology [Botany 45 + Zoology 45]), `180` minutes (3 hours), `+4` correct / `-1` wrong / `0` blank (max `720`).
- **Original Orbit questions are explicitly NOT claimed to be authentic historical examination papers.**

---

## 2. Consecutive Mock Question Supply Audit (Personal `db.sqlite3`, Read-Only)

### Independent Non-`Guided` `Pending` Pool (`1,436` rows, `265` concepts)
| Subject | Unique Families | Req / Mock | Max Consecutive Fresh Full Mocks | Difficulty Mix |
|---|---|---|---|---|
| Physics | `486` | `45` | **`10`** | Easy `276`, Medium `180`, Hard `69` |
| Chemistry | `485` | `45` | **`10`** | Easy `297`, Medium `119`, Hard `82` |
| Biology | **`411`** | `90` | **`4`** *(bottleneck)* | Easy `298`, Medium `75`, Hard `40` |

| Consecutive Full Mocks | Feasible? | Exact Shortfalls |
|---|---|---|
| **3 full mocks** (`135P / 135C / 270B`) | **YES** | None |
| **5 full mocks** (`225P / 225C / 450B`) | **NO** | **`Biology: -39` families** |
| **10 full mocks** (`450P / 450C / 900B`) | **NO** | **`Biology: -489` families** |

> `Guided` retains `647` untouched Biology families (`1,058` total Biology families across all `11,438` Pending rows) — deliberately reserved and **never silently mixed** into timed mock assessments.

---

## 3. Persistent Schema (`study/migrations/0015_mock_engine.py`)

Additive-only — **0** edits to existing `0001–0014` tables:
1. **`study_mockblueprint`** — Versioned blueprints (`full`, `subject`, `chapter`, `weak`, `custom`, `historical`), marking rules, provisional flags.
2. **`study_mockexamsession`** — Owner-scoped, workspace-isolated session, UUID `public_id`, `started_at`, `expires_at`, `submitted_at`, `submission_reason`, `subject_seconds`, immutable `result_snapshot`, `concept_findings`, `recommendations`, `shortfalls`, `CheckConstraint(duration_minutes >= 1)`.
3. **`study_mockexamitem`** — Frozen question snapshot (`stem`, `options`, shuffled `option_order`, `key`, `accepted_keys`, `dropped`, `explanation`, `diagram`, `was_previously_exposed`, `provenance`). DB-level `UniqueConstraint`: `(session, position)`, `(session, question)`, and **`(session, family_snapshot)`**.
4. **`study_mockexamresponse`** — Per-item response, `marked_for_review`, `confidence`, `seconds_spent`, submission-only `outcome` & `marks_awarded`.

---

## 4. Core Service vs Real Chrome Browser E2E Verification

| Verification Layer | Status | Exact Result |
|---|---|---|
| **Ruff lint + JS syntax** | **PASSED** | `0` Ruff errors across all edited/added Python files; `node --check study/static/mock_exam.js` clean |
| **Full SQLite suite (`study intelligence`)** | **PASSED** | **`394 / 394`** (`38.723 s`, `0` failed, `0` errors, `0` skipped) |
| **Full PostgreSQL `17.12` suite (`study intelligence`)** | **PASSED** | **`394 / 394`** (`53.576 s`, `0` failed, `0` errors, `0` skipped; embedded PG cleanly stopped) |
| **Migration rehearsal (`0001 → 0015`)** | **PASSED** | `study.test_upgrade.Upgrade.test_0001_to_current` passed with zero data loss and full integrity checks |
| **Real Google Chrome 180-Q Mock E2E** *(isolated disposable SQLite)* | **PASSED** | `ALL_51F1_REAL_CHROME_E2E_CHECKS_PASSED`: `180` palette buttons, JSON `/save/` autosave `200`, Q1 refresh recovery, timer did NOT reset, zero answer/explanation leakage (`SECRET_E2E_EXP_` absent), zero horizontal overflow at desktop light (`1440×900`), mobile light (`390×844`), mobile dark (`390×844`), confirmation `<dialog>`, exact **`10 / 720`** score (`3×4 - 2×1`), `5` attempts & `2` mistakes idempotent on reload, cross-student **`403`** |

### Verified Integrity & Post-Mock Checks
- **No answer/explanation leakage** before submission (HTML + JSON autosave whitelist).
- **Snapshot immutability** verified by mutating underlying `Question.stem`, `key`, and `explanation` mid-mock — frozen evaluation stayed exact.
- **Forced expiry** auto-submits (`state="Expired"`) and blocks edits.
- **Idempotent submission** (`select_for_update()` row lock) returns frozen `result_snapshot` with zero duplicate `Attempt`, `Mistake`, or `LearningEvent` rows.
- **Historical paper quarantine** rejects unverified/incomplete sessions via `intelligence.pyq_engine.evaluate_full_paper_eligibility()`.
- **Post-mock learning wiring:** automatically writes `Attempt` (respecting `independent=not was_previously_exposed`), `Mistake` (`Unclassified`, suspected until investigated), `LearningEvent` (`mock_attempt`), and actionable `recommendations` linking `/brain/`, `/review/`, `/practice/`, `/planner/`.

### Honest Incident Disclosure (Resolved & Verified)
During the first E2E script run, `config/database.py` ignored a custom `ORBIT_SQLITE_PATH` env var and applied `study.0015_mock_engine` + synthetic `mock_e2e_u1/u2` & `180` `e2e-*` questions to personal `db.sqlite3`. It was **immediately caught and surgically rolled back** (`migrate study 0014_student_journey_v2` + exact delete of synthetic rows). Post-rollback verification confirmed:
- Top migration: `study.0014_student_journey_v2` (all 4 `0015` tables cleanly dropped)
- `PRAGMA integrity_check = ok`, `PRAGMA foreign_key_check = []`
- Exact Phase 51B counts: `total=11,518`, `Diagnostic=304`, `Practice=498`, `Retest=420`, `Retention=214`, `Guided=10,002`, `Approved=0`, `attempts=14`, original 4 users only.
- Fixed E2E script uses dedicated `.audit/phase51f1/e2e_settings.py` with an explicit `ISOLATED_DB_CONFIRMED` assertion before migrating.

---

## 5. Minimal Least-Privilege `orbit_runtime` Grants (Review Before Live Apply)

When owner approves migrating live Supabase (`orbit` schema) via **`orbit_migrator`**:

```sql
-- 1. Pre-seed canonical blueprints via orbit_migrator (keep runtime read-only on blueprints!)
-- (Run ensure_default_blueprints() once under orbit_migrator)
GRANT SELECT ON orbit.study_mockblueprint TO orbit_runtime;

-- 2. Minimum runtime DML on session, item snapshot, and response tables
GRANT SELECT, INSERT, UPDATE ON orbit.study_mockexamsession TO orbit_runtime;
GRANT SELECT, INSERT ON orbit.study_mockexamitem TO orbit_runtime;
GRANT SELECT, INSERT, UPDATE ON orbit.study_mockexamresponse TO orbit_runtime;

-- 3. Sequence usage ONLY for runtime-inserted tables
GRANT USAGE, SELECT ON SEQUENCE orbit.study_mockexamsession_id_seq TO orbit_runtime;
GRANT USAGE, SELECT ON SEQUENCE orbit.study_mockexamitem_id_seq TO orbit_runtime;
GRANT USAGE, SELECT ON SEQUENCE orbit.study_mockexamresponse_id_seq TO orbit_runtime;
```
*(No `DELETE`, no `TRUNCATE`, no `ALTER`, no `INSERT`/`UPDATE` on `study_mockblueprint` or `auth_user`.)*

### Migration & Rollback Plan
1. Take fresh `0600` backup of Supabase `orbit` schema (`pg_dump` or JSON export) and local `db.sqlite3`.
2. Verify `orbit_migrator` applies **only** `study.0015_mock_engine`.
3. Seed default blueprints once via `orbit_migrator` (`ensure_default_blueprints()`).
4. Apply the minimal `orbit_runtime` grants above and verify denials (`DELETE` / `mockblueprint INSERT` rejected).
5. Rollback (if ever needed): `python manage.py migrate study 0014_student_journey_v2` (verified clean rollback on SQLite with `integrity_check=ok`).

---

## 6. Decoupled Aggregate Historical Intelligence & Autonomous Feedback Loop (Completed)

- **Single-source non-double-counted helpers (`intelligence/historical_learning.py`):**
  - `get_aggregate_format_distribution()`: strictly aggregate percentages from `historical_summary.json` (`N=2,959`, `17` sessions, `0` official final keys, `rights_verified=False`, zero restricted text/diagrams/PDFs). Works cleanly even when **`playable_pyqs == 0`**.
  - `bounded_aggregate_weight(concept_id, cap=0.15)`: calls `get_concept_historical_profile(..., authorized=False)` so `historical_question_refs` are always empty; shifts tie-breaks measurably (`obs=10 > obs=0`, strictly `<= 0.15`).
- **Real decision call sites wired (zero double-counting):**
  - `study/diagnostics.py:select()`: bounded `+hist_bw` tie-breaker applied strictly in `Preview` (`Reviewed`/`Demo` remain pure student-evidence + syllabus-coverage order).
  - `study/planner.py:candidates()`: applied **once** per task (`t["historical_meta"]`), never re-added in `schedule()`.
  - `study/journey_v2.py:build_master_roadmap_summary()`: exposes `historical_intelligence` (`decoupled_from_pyq_playability=True`, `no_double_counting=True`).
  - `study/mock_service.py` + `mocks/hub.html`: exposes `historical_format_reference` in both Hub and `result_snapshot`, and gently prefers historically observed concepts on equal coverage inside `full` mocks without repeating families.
- **Autonomous feedback loop verified (`study/test_phase51f1_feedback.py`):**
  - Submitted mock wrong response (`Fully confident`) → creates `Attempt` + `Mistake` (`Correction assigned`) + `LearningEvent` (`mock_attempt`) → `study/engine.py:queue()` immediately switches concept to **`Retest`** with a **fresh unseen family**.
- **Isolated PostgreSQL `17.12` grant rehearsal (`orbit_rt_51f1`, `orbit_grant_51f1`):**
  - `BLUEPRINTS_SEEDED=6`, `ALLOWED_SELECT_BLUEPRINT=6`
  - **6 / 6 forbidden ops DENIED (`InsufficientPrivilege`):** `INSERT` on `study_mockblueprint`, `DELETE` on `study_mockexamsession`, `UPDATE` & `DELETE` on `study_mockexamitem`, `DELETE` on `study_mockexamresponse`, `ALTER TABLE study_mockexamsession`.
  - Disposable rehearsal DB & role cleanly dropped.
- **Final Dual-Backend Regression Suites:**
  - SQLite: **`396 / 396 PASSED`** (`39.193 s`)
  - PostgreSQL `17.12`: **`396 / 396 PASSED`** (`52.310 s`, embedded PG stopped cleanly)

## 7. Deferred / Next Phase Items

- **Phase 51B Part 2 academic content authoring (queued cleanly — zero near-duplicate padding):** `17` concepts without Diagnostic, `38` without Retest, `72` without Retention, `40` without Practice, `228` thin explanations (`<40` chars), `247` docs without standalone worked examples.
- **Live Render deploy & live Supabase `0015` upgrade:** **Pending explicit owner approval** (do NOT auto-push or migrate!).
- **Biology consecutive mock supply:** Adding **`+39`** genuine non-Guided Biology families unlocks `5` consecutive full mocks; **`+489`** unlocks `10`.
