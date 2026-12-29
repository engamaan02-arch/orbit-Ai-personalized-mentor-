# Orbit NEET 2027 — NEET Question Quality Rubric

**Date:** 29 December 2026  
**Implementation:** `intelligence/quality_intelligence.py` + `manage.py audit_question_quality`

## Multidimensional Rubric (Provisional Engineering Heuristics)
1. Syllabus alignment & canonical concept link
2. Scientific correctness flags (subject-specific PCB checks)
3. NEET-style structure & question type (`conceptual`, `numerical`, `misconception_trap`, `graph_diagram`, `assertion_reason`, `statement_based`, `match_following`, `process_sequence`)
4. Cognitive demand & provisional difficulty tier (`L1–L4`)
5. Concept integration & numerical complexity
6. Clarity, 4-option uniqueness & blank-option checks
7. Distractor plausibility & explanation depth (`>= 20` chars)
8. Misconception relevance & family diversity
9. Historical provenance (kept strictly separate from original/generated items)

## Provisional Difficulty Tiers (`L1–L4`)
- **L1:** Foundational / prerequisite check (never confuses shortness with ease)
- **L2:** Standard NEET-style single-concept application
- **L3:** Challenging application or multi-parameter numerical
- **L4:** Multi-concept reasoning (e.g., integrated statement/assertion-reason)

All tiers are marked **provisional** until independent human review and empirical student response calibration exist.

## Subject-Specific Heuristics
- **Physics:** checks unit/dimensional markers on numerical items (`phy_missing_units`).
- **Chemistry:** checks chemistry domain vocabulary/reaction/equilibrium markers (`chem_low_domain_signal`).
- **Biology:** checks biological terminology/process markers (`bio_low_domain_signal`).

## Eligibility Matrix (9 Purposes)
Hard-blocked if `non_four_options`, `duplicate_options`, `blank_option`, or `stem_too_short`.  
`Pending` items are **never** eligible for independent `Reviewed` assessments (`Standard independent assessment`, `Adaptive diagnostic screening`, `Challenging verification`, `Corrective practice`, `Retest`, `Retention assessment`, `Mock examination` require `state == "Approved"`).
