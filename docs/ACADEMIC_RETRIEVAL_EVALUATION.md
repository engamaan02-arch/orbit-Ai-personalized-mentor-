# Academic Retrieval Evaluation (Phase 5D.4 — 100 Queries)

Evaluated on an isolated copy of personal `db.sqlite3` (`36` original docs, `124` chunks, `124` `offline/feature-hash/1/256` local embeddings, hybrid `0.6*lexical + 0.4*cosine`, heading boost `0.15`, **₹0 cost**). Raw JSON: `.audit/content-staging/reports/retrieval-100-eval.json`.

## Headline Metrics

- **Total queries:** `100` (`90` relevant + `10` off-topic/unsupported)
- **Top-1 accuracy:** **`83/90 (92.2%)`**
- **Top-5 accuracy:** **`86/90 (95.6%)`**
- **Off-topic rejected (`[]`):** **`10/10 (100%)`**
- **Avg latency:** **`12.13 ms`** | **Avg SQL queries:** **`20.9`**

| Category | Queries | Top-1 | Top-5 | Notes |
| --- | ---: | ---: | ---: | --- |
| English (Phy/Chem/Bio) | 54 | 51 (94.4%) | 52 (96.3%) | Strong across all 36 docs |
| Hinglish | 10 | 10 (100%) | 10 (100%) | Exact P0 bilingual guides hit #1 |
| Hindi scientific terms | 8 | 6 (75.0%) | 8 (100%) | Bilingual synonym map works |
| Formula queries | 7 | 7 (100%) | 7 (100%) | Exact equation match |
| Numerical descriptions | 3 | 3 (100%) | 3 (100%) | Hits worked examples |
| Conceptual doubts | 2 | 2 (100%) | 2 (100%) | Accurate section hits |
| Multi-concept queries | 3 | 3 (100%) | 3 (100%) | Good hybrid overlap |
| **Misspelled / typos** | **3** | **1 (33.3%)** | **1 (33.3%)** | **Known limit of exact/feature-hash retrieval** |
| Off-topic / unsupported | 10 | 10 (100%) | 10 (100%) | Clean empty `[]` rejection |

## Optional Local Dense Model Evaluation (Not Installed)

| Model | License | Disk | RAM | Tradeoff |
| --- | --- | ---: | ---: | --- |
| `offline/feature-hash/1/256` *(active)* | Orbit internal | `0 MB` | negligible | Fast (`12 ms`), ₹0, weak on typos (`1/3`) |
| `all-MiniLM-L6-v2` *(candidate)* | Apache-2.0 | `~90 MB` | `~250 MB` | English-strong, better paraphrase/typo; requires owner approval + re-index + PG `vector(384)` |
| `intfloat/multilingual-e5-small` *(candidate)* | MIT | `~470 MB` | `~600 MB` | Best Hindi/Hinglish semantic matching; heavier download; requires owner approval |
