# Phase 5E.4 Retrieval Benchmark (`105` Queries across `268` Docs / `1,416` Chunks)

**Setup:** Disposable copy of `db.sqlite3` (`ORBIT_AI_MODE=offline`, INR 0). Pre-eval unmocked `Reviewed` scope leakage check returned **`0` hits** (`Pending` docs completely hidden!).  
**Split:** `45` Tune + `45` Held-out (`15` P, `15` C, `15` B incl. Hinglish/typos/formulas/misconceptions) + `10` Off-topic + `5` Prompt injection = **`105` total**.

## Full Method Comparison (`1,416` Chunks, Peak Python Memory: `1.73 MB`)

| Method | Top-1 (`all_90`) | Tune (`45`) | Held-out (`45`) | Top-3 | Top-5 | MRR | Physics | Chemistry | Biology | Hinglish (`7`) | Typo (`2`) | Off-topic Rej | Injection Blk | Median / P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Old `semantic` (feature-hash)** | `58.9%` | `48.9%` | `68.9%` | `66.7%` | `66.7%` | `0.624` | `53.3%` | `50.0%` | `73.3%` | `57.1%` | `0.0%` | `6/10` | `5/5` | `117.5 / 151.7` |
| **Pure `bm25` + Query Understanding** | `96.7%` | `97.8%` | `95.6%` | `98.9%` | `98.9%` | `0.978` | `96.7%` | `96.7%` | `96.7%` | `71.4%` | `100.0%` | `2/10`* | `5/5` | `138.0 / 200.6` |
| **Weighted `hybrid` (ADOPTED)** | **`97.8%`** | **`97.8%`** | **`97.8%`** | **`98.9%`** | **`98.9%`** | **`0.983`** | **`96.7%`** | **`96.7%`** | **`100.0%`** | **`85.7%`** | **`100.0%`** | **`9/10`*** | **`5/5`** | `135.0 / 171.7` |
| **`hybrid_rrf` (RRF, k=60)** | `92.2%` | `93.3%` | `91.1%` | `96.7%` | `98.9%` | `0.948` | `90.0%` | `90.0%` | `96.7%` | `71.4%` | `50.0%` | `9/10`*** | `5/5` | `143.8 / 183.8` |

*\*After applying the scale-aware `>=2 matched tokens` off-topic gate (`intelligence/retrieval.py`), real `retrieve_detailed(..., method="hybrid")` rejected **`9/10` (`90%`)** off-topic queries (the single collision was `"football premier league transfer news"` matching heat/embryo `"transfer"`). Spot-check on 8 representative in-scope queries returned `7/8` Top-1 (`current aur voltage ka relation batao` landed on `p12-4` nonlinear I–V curve instead of `ohm`).*

## Honest Limitations

- Developer-authored relevance labels (not independent specialist-judged benchmark).
- Uncached pure-Python vector+BM25 scan averages `~135 ms` over `1,416` chunks on CPU (`5–10×` faster with warm query cache or PostgreSQL `pgvector` index).
- `typo` slice (`n=2`) and `hinglish` slice (`n=7`) are small — expand with real student queries once pilot begins.
