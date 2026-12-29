# Phase 51A — Forensic Academic Audit

**Date:** 30 December 2026 (IST)  
**Machine-Readable Report:** `.audit/phase51/concept_coverage_audit.json` (private/git-ignored, `265` canonical concepts)  
**Mode:** Strictly read-only audit — **zero** student data or production records modified.

---

## 1. Revalidated Baseline Inventory
| Metric | Verified Count |
|---|---|
| Total `study_question` rows (local SQLite) | **`11,518`** |
| Substantive original `Pending` questions | **`11,438`** (Bio `5,920`, Chem `2,767`, Phy `2,751`) |
| Independent substantive families | **`2,363`** |
| Demo questions / Placeholder stubs | `24` / `56` |
| Specialist-approved questions | **`0`** (`0` official final answer keys) |
| Canonical concepts (`nmc-2026-map2`) | **`265`** (**`0` concepts missing docs!**) |
| Academic documents / chunks / embeddings | `268` / `1,416` / `1,586` (`1,416` active + `170` legacy) |
| Exact duplicate normalized stems | **`0`** |
| Invalid options (`!=4` or dupes) / invalid key | **`0` / `0`** |
| Thin explanations (`< 40` chars) | **`228`** |
| `difficulty='Unknown'` rows | **`3,818`** (`33.4%`) |

---

## 2. Root Cause of All 10 Live Browser Audit Findings

### A. Why 53+ Places Display `"Fresh questions required"` (`VERIFIED`)
It is primarily a **purpose-classification bottleneck (`93.2%` locked in `Guided`)**, combined with `26` genuinely thin concepts:
- **Purpose distribution (`11,438` substantive Pending):**
  - **`Guided`: `10,657` (`93.2%`)** — excluded from independent mastery/retest/retention queues!
  - `Practice`: `399` (`3.5%`) | `Diagnostic`: `152` (`1.3%`) | `Retest`: `118` (`1.0%`) | `Retention`: `112` (`1.0%`)
- **Concept-level family gaps across `265` canonical concepts:**
  - `0` `Retest` families: **`178 / 265` (`67.2%`)** | `< 2` `Retest`: **`240 / 265`**
  - `0` `Retention` families: **`174 / 265` (`65.7%`)**
  - `0` `Diagnostic` families: **`169 / 265` (`63.8%`)**
  - `0` `Practice` families: **`75 / 265` (`28.3%`)**
  - `< 3` total independent families: **`26 / 265` (`9.8%`)**
- **Bottom 10 concepts by independent families:**
  `c5-5` (1 Q), `p12-6` (1 Q), `p16-5` (1 Q), `p20-10` (1 Q), `c11-5` (2), `c14-6` (2), `c2-3` (2), `c2-4` (2), `c3-1` (2), `c3-2` (2).

### B. Projectile Motion (`p2-3`) Retest Exhaustion (`VERIFIED`)
`p2-3` (*Find projectile range for level ground*) has **`16` Qs / `11` families**, **BUT** only:
- `Diagnostic`: `1` | `Practice`: `3` | **`Retest`: `1`** | **`Retention`: `0`** | **`Guided`: `6`**.
After 1 diagnostic + 1 corrective retest, `Retest` is exhausted even though 6 unused independent `Guided` families exist.

### C. AI Tutor Hinglish Failure — Reproduced (`VERIFIED`)
Exact query reproduced locally with `concept_code='c1-1'`:
> `"Meri diagnostic mein law of definite proportions wali mistake kaise fix karun? Hinglish mein simple example aur ek practice sawaal do."`

**Result:** `IntentResult.primary = 'clarify'`, `TOOLS = []`, `CITATIONS = 0`!
- Root cause 1: `intelligence/brain_intents.py` missed Hinglish mistake/teaching patterns (`mistake`, `fix`, `simple example`, `practice sawaal`).
- Root cause 2: `intelligence/brain.py` ignored the explicitly selected `concept_code='c1-1'` when intent fell back to `'clarify'`.
- Content note: `c1-1` (*Apply laws of chemical combination*) has only `3` Qs (`1` Diag, `1` Prac, `1` Retest, `0` Retention, `0` Guided) and **`1` grounded draft doc**.

### D. Capacity `435.8` vs Master Roadmap `492` Hours Mismatch (`VERIFIED`)
- `study/journey_v2.py:184` (`compute_capacity_scenarios`): uses `active_wkdays * wkday_h + active_wknds * wknd_h` (correct bucket math!).
- `study/journey_v2.py:337` (`build_master_roadmap_summary`): ignores `weekend_hours` and `rest_days`, multiplying `cap_h * days * (1 - 0.20)`.

### E. Question Format Distribution (`VERIFIED`)
- `conceptual`: `10,823` (`94.6%`) | `numerical`: `479` (`4.2%`)
- Modern structured NEET formats: **`136 / 11,438` (`1.2%`)** (`assertion_reason: 66`, `statement: 49`, `match: 21`).

### F. Full-Length Mock Exam Engine (`VERIFIED — NOT YET BUILT`)
- Existing `study/models.py:Mock` and `/mock/` only record **external** mock scores manually. There is no built-in timed 180-min NEET mock simulation with palette, mark-for-review, negative marking, and post-mock corrective roadmap.

### G. Top Source Provenance
`orbit-10k-drafts` (`9,172`), `orbit-master-2026-drafts` (`1,204`), `orbit-original-drafts` (`654`), `orbit-phase484-original` (`211`), `orbit-5e1-original-drafts` (`56`), `orbit-phase486-aligned` (`42`), `orbit-5e3-original-drafts` (`36`), `orbit-5e2-original-drafts` (`36`).
