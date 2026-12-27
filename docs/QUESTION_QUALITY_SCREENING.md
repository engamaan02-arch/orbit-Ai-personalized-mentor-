# Question Quality Screening (Phase 5C)

Automated screening separates **deterministic blockers (`Error` → `Failed`)** from **heuristic warnings (`Warning` → `Warnings`)**. **Passing screening NEVER approves a candidate for student delivery.**

## Structural & distractor checks (`intelligence/qi_screening.py`)

| Check | Severity | Trigger |
| --- | --- | --- |
| Missing stem/explanation or empty option | Error | Empty required text |
| Unsafe / injection text | Error | Matches `retrieval.unsafe()` |
| Invalid option count / key index | Error | Options ≠ 4 or key not `0..3` |
| Duplicate options | Error | Normalized option collision |
| Multiple equivalent numeric options | Error | Numeric value + unit collision across choices |
| Answer-key clue leak | Error | `answer key: A` / `correct option: B` in stem or choices |
| Lazy distractor | Warning | `all/none of the above`, `both a and b` |
| Ambiguous wording | Warning | `maybe`, `probably`, `sometimes`, etc. |
| Answer length bias | Warning | Correct option `> max(2.2x, +30 chars)` average distractor |
| Explanation alignment | Warning | Correct option shares no key words with explanation |
| Missing citation | Warning | Empty `source_citations` |

## Subject-specific checks

- **Physics:** Ohm's law (`I = V/R`), power (`P = V*I`), SI unit check, division-by-zero (`R == 0`), negative resistance (`R < 0`), tolerance `2%`. Other numerical items are flagged `phy_manual_review`.
- **Chemistry:** Mole (`n = m/M`), molarity (`C = n/V`), positive mass/molar-mass/volume bounds, atom & charge balance for simple `A + B -> C + D` equations (splits on whitespace-surrounded ` + ` so ionic charges like `Fe2+` parse accurately). Unsupported equations flag `chem_eq_unsupported`.
- **Biology:** Requires explicit source text (`bio_missing_evidence` Error if empty). Flags `< 50%` term overlap (`bio_unsupported_claim`) and diagram mentions (`bio_diagram_review`).

## Family, duplicate & exposure checks (`intelligence/qi_family.py`)

- **Exact / option-reordered duplicate:** `study.Question.fingerprint` (`Error`).
- **Numerical / template variant:** `study.Question.shape` (`Warning` — share family to protect independence).
- **Existing family collision:** `study.Question.family` (`Warning`).
- **Paraphrase heuristic:** Local 256-dim feature-hash cosine `>= 0.85` (`Warning`). **Known limits:** limited synonym vocabulary (`terms()`), so semantically identical paraphrases may produce false negatives, and short shared templates may produce false positives.
- **Zero external APIs:** All similarity checks stay strictly in-process.
- **Independence rule:** `is_family_exposed_to_user()` disqualifies both exact family and matching `shape` from independent evidence.
