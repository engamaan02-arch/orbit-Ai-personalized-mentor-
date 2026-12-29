# Personalized Master Roadmap Engine

- **Orchestration:** `study/journey_v2.py:build_master_roadmap_summary()` ranks all canonical chapters using `intelligence/historical_learning.py:compute_chapter_priority_v2()` (student gaps `35%`, historical relevance `20%` [unverified aggregate capped `<= 0.08`], retention `15%`, prerequisites `15%`, remaining syllabus `10%`, confidence mismatch `5%`).
- **Milestones:** Groups chapters into 3 phases (`Foundations & Critical Gaps`, `Core Syllabus & Structured Practice`, `Retention, Full Mocks & Review`).
- **Atomic activation:** Confirming Step 8 executes `study.planner.build()` inside `transaction.atomic()` + `lock_student()` and persists a real `StudyPlan` row in the student's active workspace.
