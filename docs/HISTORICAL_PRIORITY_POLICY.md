# Historical Priority Policy (Phase 48.5 Longitudinal Reference Addendum)

**Implementation:** `PRIORITY_WEIGHTS_V1` & `compute_chapter_priority_v2()` in `intelligence/historical_learning.py`.  
**Disclaimer:** These are **provisional configurable engineering heuristics**, NOT scientifically calibrated educational weights or official NEET 2027 chapter weightages.

## 1. Provisional Factor Allocation

| Factor | Provisional Weight | Source of Truth |
|---|---:|---|
| Student knowledge gaps | **`35%`** | Authoritative `Attempt`, `Mistake`, and diagnostic outcomes |
| Historical relevance | **`20%`** | Direct extracted 8-session sample preferred; unverified external aggregate **capped at `<= 0.08`** |
| Retention & revision due | **`15%`** | Authoritative `study.revision` / delayed-check schedule |
| Prerequisite importance | **`15%`** | Canonical knowledge graph (`study_dependency`) |
| Remaining syllabus | **`10%`** | Unassessed canonical chapters (`nmc-2026-map2`) |
| Confidence mismatch | **`5%`** | Overconfidence (`high confidence` + misses) |

## 2. Non-Negotiable Safety Invariants
1. **Direct evidence beats external aggregates:** If direct extracted question-level evidence exists for a chapter, it drives the historical component.
2. **Strict cap on unverified aggregates:** When only `owner_supplied_external_aggregate_unverified` counts are available, their contribution is strictly capped at **`UNVERIFIED_EXTERNAL_AGGREGATE_CAP = 0.08`**.
3. **Missing ≠ zero:** Missing rows (such as `Ray Optics`, `c13-ch`, `p20-ch`) are marked `missing_not_zero` — never treated as zero importance.
4. **No syllabus elimination:** Historical frequency can **never** drop mandatory syllabus chapters or override unresolved foundational prerequisites.
5. **No dataset mixing:** External `2010–2026` aggregate counts (`8,211`) and extracted `2020–2026` paper counts (`1,285`) are **never** added together.
6. **Out-of-syllabus guard:** Removed/trimmed historical topics (e.g., trimmed *p-Block*, *Transistors*, *Radioactivity* subtopics, *eye/ear* details) are never re-introduced into teaching solely because historical counts mention them.
