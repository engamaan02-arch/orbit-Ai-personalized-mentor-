# Autonomous Learning Validation — Synthetic Simulations & AI Mentor Audit

Date: 30 December 2026  
Scope: Strictly isolated in-memory SQLite simulations + read-only offline `ask_brain()` evaluation (`₹0` spend)  
**Critical honesty notice:** Simulated synthetic responses verify *system mechanics*, **NOT** real human NEET score improvement. Real-student validation requires [STUDENT_30_DAY_EVALUATION_PLAN.md](STUDENT_30_DAY_EVALUATION_PLAN.md).

---

## 1. Five-Archetype Synthetic Student Simulations (Executed Live)

| Archetype | Measured Orbit Behavior | Verified? |
|---|---|---|
| **1. Weak Biology + High-Confidence Misses** | Mock score `-2 / 8`, `high_conf_wrong=2`, `mistakes_logged=2`, `engine.queue()` immediately sets **`next_mode='Retest'`** using a **fresh unseen family** (`fresh_family_used=True`). | **VERIFIED** |
| **2. Weak Physics Numericals (Miss → Retest)** | After mock miss: `mode='Retest'` with **distinct family** (`distinct_retest_family=True`). *Observed nuance:* passing an unlinked `Attempt` keeps `Mistake` open (`Retest`) until linked via the corrective retest workflow — preserves strict evidence integrity! | **VERIFIED** *(link-required guard confirmed)* |
| **3. Excessive Guessing (`confidence='Guess'`)** | Scored `8 / 8`, preserved inside dedicated `by_confidence['Guess']` bucket (`correct=2`), flagged **`evidence_sufficiency='low_sample'`** — never misclassified as demonstrated mastery! | **VERIFIED** |
| **4. Unrealistic Target vs Limited Capacity (`1 hr/day`, `30 days`)** | Authoritative capacity engine computed **`usable_hours=20.8 h`**, triggered **`realistic_warning=True`**. | **VERIFIED** |
| **5. Planner Response to Mock Evidence** | Immediately produced `2` tasks for `sim-bio` with **`top_bio_kind='Retest'`** and single non-double-counted **`historical_meta_attached=True`**. | **VERIFIED** |

---

## 2. Offline Multilingual AI Mentor Evaluation (`intelligence.brain.ask_brain`)

All 7 probes ran strictly offline (`ORBIT_AI_MODE=offline`, **`₹0` spend**, zero external calls):

| Probe | Status | Intent | Citations | PYQ Stage | Verified Quality Check |
|---|---|---|---|---|---|
| `EN_concept` (`ohm`, English) | `ok` | `generate_practice` | `1` | `concept_explanation` | Grounded Ohm's law explanation from draft note. |
| `HI_hinglish_mistake` (`c1-1`, Hinglish) | `ok` | `explain_mistake` | `1` | `concept_explanation` | Previously broken query now routes accurately to `c1-1` laws of chemical combination! |
| `EN_study_plan` (`2 hours today`) | `ok` | `plan_study_time` | `0` | `None` | Returned `plan_proposal` (`120 min`, confirmation required before applying). |
| `HI_bio_cell` (`b3-1`, Hinglish) | `ok` | `resolve_doubt` | `1` | `concept_explanation` | Grounded in draft Biology note (`b3-1`). |
| `HI_devanagari` (`ohm`, Hindi) | `ok` | `generate_practice` | `1` | `concept_explanation` | Hindi headings (`मूल अवधारणा`, `ड्राफ्ट नोट`); underlying draft text remains English (honest gap!). |
| `EN_pyq_status` (electrostatics) | `ok` | `find_historical_pyqs` | `0` | `None` | Exact factual counts (`2,959` extracted, `17` sessions, `0` official keys, analytics-only). |
| `EN_mistakes` (no attempts) | `ok` | `explain_mistake` | `0` | `None` | Honest insufficient-evidence prompt — zero fabricated errors or mastery claims! |

---

## 3. Strategy Safeguards Confirmed
- Repeated/exposed families are strictly excluded from fresh independent mocks and retests.
- Suspected causes (`high_confidence_miss`) remain separated from confirmed multi-session gaps.
- Major schedule updates require explicit student confirmation (`proposed_plan_update.requires_student_confirmation=True`).
- Historical trends never zero out low-frequency syllabus concepts and never claim future NEET 2027 probabilities.
