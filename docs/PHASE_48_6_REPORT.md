# Orbit NEET 2027 — Phase 48.6 Historical Intelligence Refinement & Question Bank Alignment

**Date:** 29 December 2026  
**Local Backup:** `backups/pre-486-20261229-204440-IST/db.sqlite3` (mode `0600`, logical integrity verified)  
**Rehearsal:** `.audit/phase486/rehearsal.sqlite3` (double-pass idempotent `+42 / +0`)  
**Personal `db.sqlite3` post-import:** `34` migrations (`study.0013_private_preview`), `61` tables, **`11,518` total DB rows**, **`11,438` substantive non-stub Pending**, **`2,363` distinct families**, **`0` approved**, **`14` preserved student attempts**, mode `0600`, `integrity_check: ok`, `fk_check: []`, `SHA-256: 71d1654197e6996063e0897201e98d8a944ad466002a32a36433b8b713477dda`.  
**External AI / Costs / Supabase:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, paid API spend `INR 0`, Supabase untouched, zero Git commits/pushes.

## 1. Missing Slot Forensic Audit & Recovery (235 → 121!)
- **Audit causes of original `235` missing slots (2020–2026):** `128` parser/multi-column boundary missed, `64` inline OCR merged/split, `39` OCR number dropped/diagram-only, `4` physically missing pages (`neet-2023-g6`: `46/48` printed pages).
- **Conservatively recovered right from existing OCR (zero re-OCR, zero invented text):** **`+114` slots** (`2024: +31`, `2025: +21`, `2022: +17`, `2023: +14`, `Re-NEET 2026: +13`, `2026 Main: +10`, `2021: +7`, `2020: +1`).
- **Updated extraction completeness:** **`2,959 / 3,080` (`96.1%`)**, only **`121`** unresolved slots across all **17** distinct exam sessions (**18** unique SHA-256 PDFs).

## 2. Rigorous Question-Level Deduplication Audit (`2020 E1` vs `2020 G1`)
- Beyond 4-gram Jaccard (`0.5017`), question-by-question alignment matched **`155 / 166` (`93.4%` of E1, `92.8%` of G1)** one-to-one (`147` high-confidence `>= 0.72`, `8` medium `0.55–0.71`), with **`0` same-number matches and `155` reordered matches** (e.g., `E1 Q1 == G1 Q66 [1.000]`, `E1 Q3 == G1 Q135 [1.000]`, `E1 Q4 == G1 Q60 [1.000]`).
- **Verdict:** **`EQUIVALENT_REORDERED_BOOKLET_VARIANT`**. `E1` stays primary; `G1` stays deduplicated. Separate counts: **`18` PDFs · `18` booklets · `17` distinct exam sessions · `14` calendar years (`2012–2026` excl. `2014`)**.

## 3. Concept Mapping Refinement & Out-of-Syllabus Quarantine
- Upgraded **`+249`** ambiguous/unmapped records using domain terminology verified against `db.sqlite3`.
- Quarantined **`71`** historical **`out_of_syllabus_candidate_nmc_2026`** items (never forced onto unrelated current canonical concepts!).
- **Final mapping (`N = 2,959`):** **`1,623` mapped (`54.8%`: `772` high + `851` medium)** · `469` ambiguous · `71` out-of-syllabus · `796` unmapped.
- **Canonical concepts observed:** **`229 / 265` (`86.4%`)**, only **`36`** left `no_observed_sample`.

## 4. Stratified Format Classifier Validation (`N = 120`, 60 older + 60 recent)
- **Trigger-keyword false positives in sample:** **`0 / 120`**.
- **Multi-label overlap:** **`167 / 2,959` (`5.6%`)** carry `>= 2` tags.
- **Valid-only cohort split (excluding `AIPMT 2015 Cancelled` & `NEET 2026 Main`):**
  - `2012–2019` (`N=1,380`): Conceptual `68.6%`, Numerical `18.0%`, Organic `9.6%`, Statement `2.4%`, Match `2.3%`, Diagram `1.3%`.
  - `2020–2026` (`N=1,230`): Conceptual `51.7%`, Numerical `21.2%`, Organic `11.6%`, **Match `11.3%` (`+4.9×`)**, **Statement `9.8%` (`+4.1×`)**, **AR `3.1%`**, **Diagram `2.6%` (`2.0×`)**.
- **Caveat:** Zero observed `Assertion-Reason` in `2012–2019` does **not** prove absence in pre-2012 AIPMT.

## 5. Original Question Bank Alignment (`+42` Original Structured PCB Families)
- Added **`42` brand-new original independent families** (`orbit-phase486-aligned`: **14 Physics + 14 Chemistry + 14 Biology** — **15 Match-the-Following, 15 Statement I/II, 12 Assertion-Reason**, `Pending`, **NOT PYQ**, zero inflated difficulty labels).
- Live post-alignment structured counts (`11,438` substantive Pending Qs, `2,363` families):
  - `match_the_following`: **`21`** (`0.18%`, up from `6` [`+250%`]) vs full corpus `6.6%`
  - `statement_based`: **`52`** (`0.45%`, up from `37` [`+41%`]) vs full corpus `5.3%`
  - `assertion_reason`: **`63`** (`0.55%`, up from `51` [`+24%`]) vs full corpus `1.3%`
  - `numerical_calculation`: **`1,147`** (`10.03%`) vs full corpus `19.5%`
  - `overrepresented_families_ge10`: **`106`** (capped in adaptive selection) · `hard_label_count`: **`185`** (`189` Hard-tier items flagged by structural benchmark).

## 6. Verification & End-to-End Student Integration
- **Checks & tests:** `manage.py check` OK · `makemigrations --check --dry-run` no drift · `ruff check` passed · **`82 / 82 OK` (`7.976 s`)** across `intelligence.test_chapter_frequency_ref`, `intelligence.test_historical_learning`, `study.test_phase485`, `intelligence.test_phase5e`, `intelligence.test_phase5f`, `study.test_journey_auth`, `study.test_diagnostics`, `study.test_content`.
- **Real Google Chrome E2E (`1440×900`, rehearsal copy):** Verified `/preview/` (`11438`), `/preview/questions/` (`11438`), `/historical/` (`2959`), `/map/` (`265 concepts`), `/onboarding/confidence/` (`50`), `/onboarding/diagnostic/` (`50`), and `/baseline/`.
- **Remaining blockers:** `0` official NTA/CBSE final answer keys (`1,736` compilation/coaching keys only), `rights_verified=False` across all 18 PDFs, `0` specialist-approved questions, `AIPMT 2012 Prelims` & `AIPMT 2014` missing, large remaining Match/Statement/AR/Numerical format gap vs modern NEET, legacy `study/test_upgrade.py` drift, PostgreSQL re-run, Supabase sync, and production SMTP.
