# Adaptive Diagnostic Policy (`preview-full-syllabus-v2`)

- **Replaces legacy `pilot-1` (3/3/3)** for authorized `Preview` accounts while preserving `Demo` and approval-gated `Reviewed` policies intact.
- **Target Blueprint (`90` Qs total, configurable):**
  - Stage A (`Broad baseline`): up to `50` questions (`allocation`: Physics `20`, Chemistry `20`, Biology `15`), `75 min`, sampling distinct chapters across PCB (never skipping high-confidence chapters!).
  - Stage B (`Investigation`): up to `25` questions, `40 min`, targeting misses, uncertain answers, high-confidence errors, and low-confidence correct answers.
  - Stage C (`Confirmation`): up to `15` questions, `25 min`, verifying findings with fresh independent families.
- **Safety Invariants:** Active-assessment solution protection, pause/resume support, family independence (no repeated memorized variants), `academic_ready=False` / provisional labeling, zero unverified PYQs inside scored assessments.
