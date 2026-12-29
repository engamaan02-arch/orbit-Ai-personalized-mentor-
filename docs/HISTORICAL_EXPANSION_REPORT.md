# Historical Corpus Expansion Report (2012–2026, 18 PDFs / 17 Sessions)

**Date:** 29 December 2026  
**External AI / Cost:** `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, paid API spend `INR 0`.  
**Rights & Keys:** `rights_verified=False` on all **18** owner-supplied PDFs. **`0` official NTA/CBSE final keys** (`1,736` coaching/ExamGOAL keys parsed: `1,558` ExamGOAL + `178` Xylem 2021). Raw PDFs and extracted text stay strictly private/Git-ignored inside `.audit/historical-papers/`.

## 1. Corpus Verification (Dynamically Discovered)
- **PDFs discovered:** **`18`** (`18` distinct SHA-256 hashes; `omffqn-2022021698.pdf` absent, `neet - 2020-question-paper. pdf` present)
- **Distinct examination sessions:** **`17`** (`2020 E1` & `G1` deduplicated via 4-gram Jaccard `0.5017`)
- **Calendar years covered:** **`14`** (`2012, 2013, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026`)
- **Missing sessions in 2012–2026 window:** **`AIPMT 2012 Prelims`**, **`AIPMT 2014`**, plus **2005–2011 AIPMT** sessions remain unacquired.
- **Total extracted primary unique questions:** **`2,845 / 3,080` (`92.4%`)**

## 2. Newly Added ExamGOAL Compilations (`2012–2019`, 100% Extracted!)

| Session | Year | Extracted / Expected | Keys Parsed (Multi) | Session Status |
|---|---:|---:|---:|---|
| AIPMT 2012 Mains | 2012 | `120 / 120` (`100.0%`) | `119` (`2` multi) | Valid historical exam |
| NEET UG 2013 | 2013 | `180 / 180` (`100.0%`) | `180` (`1` multi) | Valid historical exam |
| AIPMT 2015 (Cancelled) | 2015 | `180 / 180` (`100.0%`) | `180` (`0`) | **`cancelled_design_evidence_only`** |
| AIPMT 2015 (Re-Exam) | 2015 | `180 / 180` (`100.0%`) | `180` (`0`) | Valid historical exam |
| NEET UG 2016 Phase 1 | 2016 | `180 / 180` (`100.0%`) | `179` (`3` multi) | Valid historical exam |
| NEET UG 2016 Phase 2 | 2016 | `180 / 180` (`100.0%`) | `180` (`1` multi) | Valid historical exam |
| NEET UG 2017 | 2017 | `180 / 180` (`100.0%`) | `180` (`3` multi) | Valid historical exam |
| NEET UG 2018 | 2018 | `180 / 180` (`100.0%`) | `180` (`1` multi) | Valid historical exam |
| NEET UG 2019 | 2019 | `180 / 180` (`100.0%`) | `180` (`1` multi) | Valid historical exam |

**Pairwise Separation Checks (4-gram Jaccard):**
- `NEET 2020 E1 vs G1`: **`0.5017`** → **deduplicated** (same exam, alt booklet)
- `AIPMT 2015 Cancelled vs Re-Exam`: **`0.0540`** → **distinct**, kept separate
- `NEET 2016 Phase 1 vs Phase 2`: **`0.0512`** → **distinct**, kept separate
- `NEET 2026 Main vs Re-NEET 2026`: **`0.0043`** → **distinct**, kept separate

## 3. Era Shift: `2012–2019` vs `2020–2026` (Descriptive Only)

| Format | `2012–2019` (`N=1,560`) | `2020–2026` (`N=1,285`) | Shift |
|---|---:|---:|---:|
| Conceptual / factual | `69.4%` | `50.4%` | `-19.0 pp` |
| **Match-the-Following** | `2.1%` | **`12.1%`** | **`+5.8×`** |
| **Statement-based** | `2.2%` | **`9.0%`** | **`+4.1×`** |
| **Assertion-Reason** | `0.0%` | **`3.0%`** | **NTA-era addition** |
| Numerical calculation | `17.8%` | `21.7%` | `+3.9 pp` |
| Organic reaction reasoning | `9.1%` | `12.9%` | `+3.8 pp` |
| Diagram-dependent | `1.4%` | `2.8%` | `2.0×` |

## 4. Mapping & Integration Impact (`nmc-2026-map2`, `265` concepts)
- **Concept mapping:** **`1,387 / 2,845` mapped (`48.7%`: `721` high-confidence + `666` medium-confidence)**, `613` ambiguous, `845` unmapped (never forced).
- **Canonical concepts with observed appearances:** **`215 / 265` (`81.1%`!)**, up from `169 / 265` (`50` still `no_observed_sample`).
- **Live Explorer & AI Brain:** `historical_summary.json`, `enriched_historical_records.json`, `concept_historical_profiles.json`, `chapter_frequency_reference.json`, and `era_comparison_2012_2026.json` are all refreshed and served automatically to `/historical/`, Learn concept pages (`/map/nmc-2026-map2/<code>/`), Diagnostics, and AI Brain tools!
- **Known parser note:** ExamGOAL `"Out of syllabus"` markers appear as section headers inside answer-key blocks (1 marker flagged per file by the current regex rather than attributing every subsequent item beneath that header). Independent canonical NMC 2026 mapping remains authoritative.
