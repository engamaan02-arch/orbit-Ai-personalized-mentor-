# Mentor Evaluation · Phase 5B.5 (Offline Synthetic Acceptance)

**28 December 2026.** All evaluations below used disposable SQLite and loopback PostgreSQL 17.12 databases with synthetic Demo/Reviewed fixtures and offline/mocked providers. **No external AI calls, real student data, or academic approvals were used.**

## Scenarios A–P (`intelligence/test_mentor.py`)

| Scenario | Test | Outcome |
| --- | --- | --- |
| A · Beginner concept explanation | `test_a_beginner_concept_explanation` | Passed — `Foundational`, `foundational_intro`, unassessed not marked weak, citation valid |
| B · Adapted to repeated mistakes | `test_b_adapted_to_repeated_mistakes` | Passed — switched to `alternate_corrective` / `Foundational` |
| C · Numerical & incremental hints | `test_c_numerical_and_hint_ladder` | Passed — Given/Relation/Units/Check steps + progressive `Hint 1/3 → 2/3 → 3/3` |
| D · Incorrect premise correction | `test_d_incorrect_premise_correction` | Passed — corrected voltage/current inversion with cited relation |
| E · Mistake explanation | `test_e_mistake_explanation_does_not_resolve` | Passed — surfaced cause; `Mistake.status` stayed `Correction assigned` |
| F · Prerequisite gap guidance | `test_f_prerequisite_gap_guidance` | Passed — reviewed `Required` gap surfaced; PII excluded from `external_safe` |
| G · All 9 teaching modes | `test_g_all_nine_modes` | Passed — all 9 modes returned `status="ok"` |
| H · Continuity, summary & idempotency | `test_h_continuity_summary_and_idempotency` | Passed — duplicate `request_id` returned same turn with 0 extra charged usage; `user_edited` summary preserved |
| I · Hindi & Hinglish handling | `test_i_hindi_and_hinglish` | Passed — matching language copy and verbatim citation preserved |
| J & K · Citations & missing evidence | `test_j_k_citations_and_missing_evidence` | Passed — missing/empty Reviewed returned `insufficient`; tampered citation rejected |
| L · Prompt injection resistance | `test_l_prompt_injection_resistance` | Passed — rejected in query and `MentorMemoryNote` |
| M · Assessment & leak prevention | `test_m_assessment_guard_and_leak_prevention` | Passed — open attempt (even `hint` mode), open diagnostic, and reserved mock shape blocked |
| N · Private context blocked externally | `test_n_private_context_blocked_externally` | Passed — `DataClass.PRIVATE` denied on both `GROQ` and `GEMINI` adapters |
| O · Disabled & quota fallback | `test_o_disabled_and_quota` | Passed — `ORBIT_AI_STOP=True` disabled; `user_daily=2` blocked next call; `/planner/` stayed HTTP 200 |
| P · Isolation, deletion & retention | `test_p_isolation_deletion_and_retention` | Passed — cross-owner/workspace denied; hard delete preserved `Usage`; expired session purged |
| Extras | `test_feedback_proposals_and_admin`, `test_revoked_document_blocks_subsequent_mentor_calls`, `test_false_mastery_claim_rejected` | Passed — unsafe URLs/redirects/false mastery claims rejected; source revocation failed closed |

## Benchmark (`python -m intelligence.mentor_benchmark`, in-memory SQLite)

Single synthetic Demo student, 24-chunk document, warm median over 5 runs:

| Operation | Median ms | SQL |
| --- | ---: | ---: |
| `context_build` | 7.50 | 16 |
| `memory_snapshot` | 1.60 | 4 |
| `session_list` | 0.59 | 1 |
| `rag_retrieve` | 3.82 | 6 |
| `mentor_ask_no_persist` | 24.19 | 46 |
| `mentor_ask_persist` | 22.65 | 58 |

Local timings exclude network latency, concurrent multi-user load, and hosted Ireland Session pooler round trips (previously `~2.2s` for semantic retrieval).

## Browser acceptance (`intelligence/mentor_browser_checks.py`)

Verified on headless Chrome at **390×844** (mobile, `scrollWidth <= 390`) and **1440×900** (desktop): login → `/mentor/` → offline badge → `numerical` mode → citation rendering → reload persistence → feedback save → `insufficient` banner → session deletion. No physical-device claim.

## Honest boundary

Synthetic acceptance proves **contract, isolation, safety, and offline UX compliance only**. Genuine academic teaching effectiveness, Hindi/Hinglish glossary quality, and student-facing external provider readiness remain unvalidated.
