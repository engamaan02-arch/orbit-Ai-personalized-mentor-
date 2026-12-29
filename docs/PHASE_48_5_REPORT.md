# Orbit NEET 2027 — Phase 48.5 Historical NEET Intelligence & Private Preview Report

**Date:** 29 December 2026  
**Local Backup:** `backups/pre-485-20261229-202315-IST/db.sqlite3` (mode `0600`, logical integrity verified)  
**Rehearsal:** `.audit/phase485/rehearsal.sqlite3` (`34` migrations, `61` tables, double-pass idempotent `+18 / +0`)  
**Personal `db.sqlite3` post-upgrade:** `study.0013_private_preview`, `34` migrations, `61` tables, mode `0600`, `integrity_check: ok`, `fk_check: []`, `14` student attempts preserved intact, `SHA-256: 347802c50b0e0cfdd59ef4685efaad45feb07a65f6b6cb508f996d72456e5182`  
**Owner Private Preview Access:** Enabled **only** for designated account `areeba` (`user_id=2`, `username='demo'`, `is_staff=False`). Default disabled for every other account (including staff).  
**External AI / Costs / Remote DB:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, paid API spend `INR 0`, Supabase untouched, zero Git commits/pushes.

## 1. Owner-Supplied Historical PDFs (Local Offline Vision OCR + Text Extraction)

Tooling: Native macOS arm64 **Apple `PDFKit` + `Vision` (`VNRecognizeTextRequest` `.accurate`)** CLI compiled locally (`.audit/historical-papers/bin/pdf_ocr`, 100% offline, ₹0 cost, 236 scanned pages in `44.7 s`) + `pypdf` for the text-based 2021 PDF (37 pages).

- **PDFs discovered:** **`9`** (`omffqn-2022021698.pdf` absent; new `neet - 2020-question-paper. pdf` present!)
- **Unique SHA-256 PDFs:** **`9`** (all distinct file hashes)
- **Distinct exam sessions analyzed:** **`8`** (2020–2026 incl. Re-NEET 2026)
- **Cross-booklet deduplication caught:** `2022021698.pdf` (`G1`, `KANHA`) and `neet - 2020-question-paper. pdf` (`E1`, `KANHA`) have distinct SHA-256 hashes but **`0.502` 4-gram Jaccard (`66.8%` containment)** → alternate booklet codes of the **exact same NEET 2020 exam**. Deduplicated so NEET 2020 counts once (`E1` primary).
- **Re-exam separation verified:** `NEET 2026 Main` vs `Re-NEET 2026` have **`0.004` 4-gram Jaccard** → completely distinct 180-question papers, kept strictly separate (existing matrix records `NEET-2026-INIT` as `Cancelled (CBI probe)` on `2026-05-03` and `NEET-2026-RE` as `Re-Exam` on `2026-06-21`).

| Session | Year | Booklet | Pages | Extracted / Expected | Coverage | OCR Conf | Key Authority | Keys Parsed | Diagram Qs |
|---|---:|---|---:|---:|---:|---:|---|---:|---:|
| NEET UG 2020 (Main, primary) | 2020 | `E1` (`KANHA`) | 24/24 | `170 / 180` | `94.4%` | `0.868` | `missing` | `0` | `1` |
| *NEET UG 2020 (alt variant, deduped)* | 2020 | `G1` (`KANHA`) | 24/24 | *`165 / 180`* | *`91.7%`* | `0.856` | `missing` | `0` | *`1`* |
| NEET UG 2021 (Xylem Learning) | 2021 | Unmarked | 37/37 | `192 / 200` | `96.0%` | `1.000` (text) | `coaching_provided` | **`178`** | `2` |
| NEET UG 2022 | 2022 | `R6` | 25/25 | `173 / 200` | `86.5%` | `0.932` | `missing` | `0` | `5` |
| NEET UG 2023 (Hindi+English) | 2023 | `G6` | 46/48 | `139 / 200` | `69.5%` | `0.902` | `missing` | `0` | `4` |
| NEET UG 2024 (typeset repro) | 2024 | Unmarked | 29/29 | `160 / 200` | `80.0%` | `0.957` | `graphical_unverified` | `0` | `3` |
| NEET UG 2025 (Brilliant Pala) | 2025 | `47` (`NARMADA`) | 30/30 | `140 / 180` | `77.8%` | `0.963` | `graphical_coaching_unverified` | `0` | `6` |
| NEET UG 2026 (Initial/Main, Brilliant Pala) | 2026 | Unmarked (watermarked) | 30/30 | `159 / 180` | `88.3%` | `0.965` | `graphical_coaching_unverified` | `0` | `4` |
| Re-NEET UG 2026 (Brilliant Pala) | 2026 | Unmarked | 28/28 | `152 / 180` | `84.4%` | `0.947` | `graphical_coaching_unverified` | `0` | `11` |
| **Primary Unique Total** | **2020–2026** | **8 sessions** | **249** | **`1,285 / 1,520`** | **`84.5%`** | — | **`0` official NTA keys** | **`178` coaching** | **`36`** |

**Rights & Provenance:** `rights_verified=False` for all 9 owner-supplied PDFs. Raw PDFs and full extracted text stay strictly private and Git-ignored inside `.audit/historical-papers/`. Zero watermarks removed.

## 2. Historical Pattern Statistics (Descriptive Only, `N = 1,285`)

- **Subject distribution:** Biology `662`, Chemistry `322`, Physics `301`.
- **Format mix (multi-label):** Conceptual/factual **`648` (`50.4%`)**, Numerical calculation **`279` (`21.7%`)**, Organic reaction **`166` (`12.9%`)**, Match-the-Following **`155` (`12.1%`)**, Statement-based **`116` (`9.0%`)**, Assertion-Reason **`38` (`3.0%`)**, Diagram-dependent **`36` (`2.8%`)**.
- **Format gap uncovered vs Orbit original bank:** Historical NEET sample has **`~24.1%`** structured multi-part formats (`Match`+`Statement`+`AR`), while Orbit's original bank had **`< 1%`** (`97 / 11,378 = 0.85%`). Addressed initial seed with **18 brand-new original structured-format families** (`orbit-phase485-structured`, 6 Physics + 6 Chemistry + 6 Biology, `Pending`, **NOT PYQ**).
- **Canonical concept mapping (`nmc-2026-map2`, 265 concepts):** `335` high-confidence + `191` medium-confidence = **`526` mapped (`40.9%`)**, `188` ambiguous, `571` unmapped (never forced).
- **Difficulty benchmark (uncalibrated, `specialist_reviewed=0`, `empirically_calibrated=False`):**
  - Historical sample structural heuristic: `L1: 759`, `L2: 244`, `L3: 232`, `L4: 50`.
  - Original bank (`11,378` evaluated before `+18` batch): raw DB difficulty labels `Easy: 1810, Medium: 5588, Hard: 162, Unknown: 3818` → historical-structure heuristic downgraded `189` Hard-tier items to `L1/L2` (including 1 routine single-step pattern flag).

## 3. Private Preview Workspace & Complete Academic Access

- **Additive migration:** `study.0013_private_preview` (`AccountSecurity.{preview_enabled, preview_granted_at, preview_granted_by}`).
- **Strict authorization:** Default `False` for all users (including staff). Admin toggle UI at `/preview/access/`.
- **Strict evidence isolation:** `Demo`, `Preview` (`academically_eligible=False`), and `Reviewed` (approval-gated, **`0` approved**) never contaminate one another.
- **New/updated routes:** `/preview/` (hub), `/preview/questions/` (paginated 25/page browser over all **`11,396`** substantive Pending Qs, **`56`** stubs inspect-only, **`24`** demo, **`0`** approved), `/preview/questions/<id>/` (active-assessment solution lock), `/preview/questions/<id>/practice/` (isolated unverified Practice launcher), `/preview/access/` (staff toggle), `/historical/` (authorized Explorer backed by real extraction summary), `/map/` (`Draft` syllabus enabled in `Preview`: **`50` chapters / `99` topics / `265` concepts** + connected `Document`/`Chunk`/formula/misconception/practice bundle), `/onboarding/diagnostic/` + `/diagnostics/` (`Preview · full-syllabus provisional` launching live multi-stage diagnostic!).
- **AI Brain tool integration:** `intelligence/brain_tools.py:_t_get_exam_metadata` surfaces factual aggregate summary (`N=1,285`, `rights_verified=False`, `0` official NTA keys) strictly to authorized staff/Preview users.

## 4. Verification Results

- **Django checks & drift:** `manage.py check` clean, `makemigrations --check --dry-run` no changes, `ruff check` passed, `node --check` passed on all `study/static/*.js`.
- **Full SQLite suite:** `346 / 348` initial pass; fixed `intelligence.test_phase5e` (`official NTA final keys: no_data`), **re-run `19 / 19 OK`** (`study.test_phase485`, `study.test_journey_auth`, `intelligence.test_phase5e`). Remaining 1 pre-existing failure: `study.test_upgrade.Upgrade.test_0001_to_current` (hardcoded legacy assertion expecting `[("0011_coaching", False)]` predating `0012`/`0013`).
- **Real Google Chrome visual & E2E verification (rehearsal copy `:8001`):**
  - Caught & fixed legacy email-verification lockout bug in `study/auth_service.py:email_verified_or_legacy` (username-only legacy accounts with `normalized_email=None` stay usable).
  - Caught & fixed `Draft` syllabus filter in `study/map_views.py`, `study/mastery.py`, `study/diagnostics.py` so authorized `Preview` loads all `265` concepts (`50` chapters).
  - Polished Question Browser & Historical Explorer table column widths (`1440×900`, zero clipping, zero overflow).
  - Confirmed live **`Start full-syllabus Preview diagnostic →`** click launched `/quiz/17/` serving our new `p485-b-01` Match-the-Following diagnostic question!
- **Screenshots:** `.audit/phase485/screenshots/{preview_hub_1440,question_browser_v2_1440,historical_explorer_v2_1440,learn_map_v2_1440,onboarding_diag_v2_1440,preview_diag_live_1440}.png`.

## 5. Remaining Academic & Permission Blockers
- **`0` official NTA final answer keys** (178 coaching-provided keys parsed from NEET 2021 only; 2024/2025/2026/Re-NEET 2026 graphical tick marks need visual/official NTA key verification).
- **`rights_verified=False`** on all 9 owner-supplied PDFs — keep private/git-ignored.
- **`0` specialist-approved questions**; `Reviewed` workspace stays locked.
- **Format gap remains large:** Only `18` new original structured questions added in this milestone — further batches of original Match/Statement/Assertion-Reason questions are still recommended.
- **Legacy `study/test_upgrade.py`** assertion still targets `0011_coaching`.
- **Supabase sync, live external AI, production SMTP** remain pending/disabled.


## 6. Addendum — Historical Evidence-Driven Learning Intelligence
- **Enriched records (`confirmed` vs `inferred`):** `1,285` records + **`265 / 265`** canonical concept profiles (`169` observed, `96` `no_observed_sample`, top observed: `b5-2` `17` across `7` sessions, `b10-1` `14/6`, `c6-6` `14/7`).
- **Centralized service:** `intelligence/historical_learning.py` wired into Learn (`/map/`), Diagnostics (`study/diagnostics.py`), AI Brain (`get_historical_learning_profile`, `recommend_historical_study_action`), Mistake recovery, bounded Planner priority (`max +0.15`), Mock provenance blueprints, and Content Quality Feedback (`11,396` Qs, `106` overrepresented families `>=10`, `match 0.05% vs 12.1%`, `statement 0.32% vs 9.0%`, `AR 0.45% vs 3.0%`).
- **Verification:** `21 / 21 OK` (`intelligence.test_historical_learning`, `study.test_phase485`, `intelligence.test_phase5e`, `intelligence.test_phase5f`), Student A vs B distinct decisions verified, mock reserve protected, zero fake PYQ mocks.
- **Docs:** `docs/HISTORICAL_LEARNING_INTELLIGENCE.md`, `docs/PYQ_USAGE_POLICY.md`, `docs/HISTORICAL_DECISION_EVALUATION.md`.


## 7. Addendum — Longitudinal Chapter & Topic Frequency Reference (2010–2026)
- **External aggregate reference (`owner_supplied_external_aggregate_unverified`):** **`80` entries / `8,211` aggregate reported counts** (Biology `32 / 3,917`, Chemistry `21 / 2,017`, Physics `27 / 2,277`), mapped cleanly onto `48 / 50` canonical `nmc-2026-map2` chapters (`0` duplicate chapters created, `0` fake PYQs inserted).
- **Missing ≠ zero:** `Ray Optics and Optical Instruments` (`p16-ch`), `c13-ch`, and `p20-ch` explicitly flagged `missing_not_zero`.
- **Independent cross-validation:** Compared without summing against extracted `2020–2026` sample (`N=1,285` extracted / `526` mapped) → **`6` flagged divergences/missing rows**.
- **Priority engine (`PRIORITY_WEIGHTS_V1`):** `knowledge_gaps 35%`, `historical_relevance 20%`, `retention_revision 15%`, `prerequisites 15%`, `remaining_syllabus 10%`, `confidence_mismatch 5%`. Direct extracted sample preferred; unverified external aggregate strictly capped `<= 0.08`.
- **Brain tool:** Added `get_chapter_frequency_reference` (strictly separates external unverified aggregate from extracted paper stats).
- **Docs:** `docs/CHAPTER_FREQUENCY_REFERENCE.md`, `docs/HISTORICAL_REFERENCE_MAPPING.csv`, `docs/HISTORICAL_PRIORITY_POLICY.md`.
