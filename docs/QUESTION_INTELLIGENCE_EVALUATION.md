# Question Intelligence Evaluation · Phase 5C (Offline Synthetic Acceptance)

**28 December 2026.** Disposable SQLite and loopback PostgreSQL 17.12 only, offline deterministic generation & mocked providers. **Zero external AI calls, ₹0 spend, zero academic approvals.**

## Scenarios A–V (`intelligence/test_qi.py`)

| Scenarios | Test | Outcome |
| --- | --- | --- |
| A | `test_a_valid_physics_numerical` | Passed — Ohm numerical `Passed`, `difficulty_calibrated=False`, `review_status="Pending"` |
| B & C | `test_b_c_physics_invalid_answer_and_units` | Passed — `phy_answer_mismatch`, `phy_unit_mismatch`, `phy_div_zero` caught |
| D & E | `test_d_e_chemistry_valid_and_invalid` | Passed — mole candidate `Passed`; unbalanced atoms (`H2 + O2 -> H2O`), charge (`Fe2+ -> Fe3+`), and `chem_answer_mismatch` caught |
| F & G | `test_f_g_biology_evidence_and_unsupported_claim` | Passed — evidence-grounded candidate ok; unsupported claim flagged `bio_unsupported_claim` |
| H & I | `test_h_i_duplicate_and_ambiguous_options` | Passed — `duplicate_options` and `multiple_correct_options` (`2.0 A` vs `2 A`) rejected |
| J, K, L | `test_j_k_l_family_and_exposure` | Passed — exact/reordered duplicate, numeric variant `shape`, and exposed family check |
| M & N | `test_m_n_missing_reviewed_evidence_and_isolation` | Passed — empty `Reviewed` blocked (`Insufficient`); Demo never enters `Reviewed` pool |
| O | `test_o_unauthorized_approval_rejected` | Passed — non-staff generation/review & self-review on `Reviewed` denied |
| P & Q | `test_p_q_revision_and_idempotent_import` | Passed — `revision=2` linked to parent; repeated `handoff_to_import()` idempotent, creates `Question.state="Pending"` only |
| R, S, T | `test_r_s_t_quota_privacy_and_injection` | Passed — `user_daily=0` blocked (`quota`); `DataClass.PRIVATE` denied on `GROQ`/`GEMINI`; injection rejected |
| U & V | `test_u_v_idempotency_and_mastery_unchanged` | Passed — duplicate `request_id` returns same request; attempts/mastery untouched; non-staff `/qi/` → 403 |

## Benchmark (`python -m intelligence.qi_benchmark`, in-memory SQLite)

| Operation | Median ms | SQL |
| --- | ---: | ---: |
| `candidate_validation` | 0.04 | 0 |
| `duplicate_family_screen` | 1.06 | 6 |
| `rag_retrieve` | 1.95 | 6 |
| `review_queue_read` | 0.71 | 1 |
| `batch_generate_screen_5` | 2.30 | 7 |

Local single-user synthetic observations only — not production throughput claims.

## Browser acceptance (`intelligence/qi_browser_checks.py`)

Verified headless Chrome at **390×844** (mobile, `scrollWidth <= 390`) and **1440×900** (desktop): staff login → `/qi/` → select Physics `ohm` → generate draft → candidate queue `(1)` → detail & screening findings → mark `Eligible for import` → handoff button visible. Viewport simulation only (no physical-device claim).

## Honest boundary

Passing automated screening establishes **structural/contract hygiene only**, not universal scientific correctness or academic validation. Specialist review and rights clearance remain mandatory before student delivery.
