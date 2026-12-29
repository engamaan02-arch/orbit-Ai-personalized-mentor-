# Orbit NEET 2027 — Confidence Calibration Policy

**Date:** 29 December 2026  
**Model:** `study.models.ChapterConfidence`

## Strict Separation Invariants
1. **Unanswered ≠ 0%:** New chapters default to `status="unanswered", confidence=None`. An untouched slider is **never** saved as `0%`.
2. **Explicit states:** `unanswered`, `not_studied` (`confidence=None`), `unsure` (`confidence=None`), and `rated` (explicit integer `0..100`, including explicit `0%`). Enforced via both `clean()` and DB `CheckConstraint`.
3. **Subjective ≠ Mastery:** `ChapterConfidence` never alters `Attempt`, `Mistake`, `LearningEvent`, or authoritative mastery state.

## Calibration Classification (Requires `>= 2` Independent Families)
| Code | Rule | Intervention |
|---|---|---|
| `insufficient` | `< 2` independent families or non-numeric rating | Collect additional fresh-family evidence before labeling |
| `overconfidence` | Rated `>= 70%`, independent accuracy `< 50%` | Trigger foundational check & prerequisite review |
| `underconfidence` | Rated `<= 40%`, independent accuracy `>= 75%` | Step up to standard/challenging verification |
| `calibrated` | `|confidence - accuracy| <= 25` | Continue normal spacing & retention schedule |
| `contradictory` | All other wide divergences | Recheck with a fresh independent family |

Small samples never produce definitive psychological labels.
