# Orbit NEET 2027 — Full-Syllabus Adaptive Diagnostic

**Date:** 29 December 2026  
**Source:** `study/journey_service.py`, `study/diagnostics.py`, `study/diagnostic_policy.py`

## Canonical Syllabus Coverage
Uses the active canonical `SyllabusVersion` dynamically (`nmc-2026-map2` provisional for 2027 on personal SQLite: **50 units / 50 internal chapters** — Physics `20`, Chemistry `20`, Biology `10`; **99 topics**; **265 learning objectives**). No hardcoded small chapter lists exist.

## Four-Stage Blueprint (`DiagnosticBlueprint`)
- **Stage A — Broad Syllabus Screening:** Every canonical chapter receives representative coverage where eligible independent families exist. **High-confidence chapters are never skipped.**
- **Stage B — Adaptive Confirmation:** Follow-up questions from **distinct question families** adapt difficulty based on answer correctness, self-reported confidence, and contradictions.
- **Stage C — Prerequisite Investigation:** Repeated misses (`>= 2`) trigger foundational (`L1`) and reviewed direct-dependency probes.
- **Stage D — Baseline Finalization:** Emits chapter-level proficiency bands, confidence calibration, uncertainty notes, and explicit unassessed/insufficient-inventory flags.

## Confidence-Driven Difficulty Policy (Provisional)
| Chapter Rating | Starting Tiers | Strategy |
|---|---|---|
| `not_studied` / `unsure` / `0–39%` | `L1` | Accessible NEET foundation (never penalized) |
| `40–69%` | `L1`, `L2` | Foundation & standard NEET application |
| `70–84%` | `L2`, `L3` | Standard & challenging verification |
| `85–100%` | `L2`, `L3`, `L4` | Independent verification (never skipped) |

- Strong independent performance on a low-confidence chapter steps difficulty up (`L1 → L2 → L3 → L4`).
- Repeated misses on a high-confidence chapter step down to `L1` prerequisite investigation.
- Sitting cap: `25` questions per sitting with `10` min recommended break; pause/resume/autosave reuse `DiagnosticSession`.

## Academic Gate
Pending questions are strictly blocked from `Reviewed` independent diagnostics (`approved=0` on personal DB). Coverage limitations are displayed honestly per chapter rather than fabricating scores or substituting unapproved content.
