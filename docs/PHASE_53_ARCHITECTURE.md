# Phase 53 — Autonomous Adaptive NEET Preparation Brain Architecture

Date: 30 December 2026  
Policy Version: `phase53-orchestrator-v1`  
External AI Spend: **₹0** (`ORBIT_AI_MODE=offline` deterministic orchestration)  
Schema Migrations Added: **0** (local `db.sqlite3` & live Supabase stay at `study.0015_mock_engine`)

## 1. Core Architectural Principle
Orbit operates as **one coordinated deterministic adaptive system** rather than disconnected tools:

```
Student completes activity
  → Canonical Attempt / Mistake / MockExamSession / LearningEvent written atomically
  → study/orchestrator.py (decide_next_activity) reads canonical evidence
  → Classifies 8-state difficulty-aware mastery + backlog + assessment cadence + target feasibility
  → Routes student directly to the single best next action (with explicit reason, time, & next step)
```

No parallel mastery database, duplicate question store, or paid LLM API is introduced.

## 2. Reused Authoritative Engines vs New Thin Layers

| Layer | Module | Role |
|---|---|---|
| Central Orchestrator | [study/orchestrator.py](file:///Users/amaan/Developer/NEET-AI/study/orchestrator.py) | Single deterministic `decide_next_activity()` packet, 8-state difficulty-aware mastery, 7-day sustainable backlog recovery, assessment cadence, target feasibility, external lecture/PW hook, and sub-branch analytics. |
| Safe Question Reporting | [study/reporting.py](file:///Users/amaan/Developer/NEET-AI/study/reporting.py) | Append-only `LearningEvent` issue flag (`question_reported:<hash>`) with 9 reasons. **Zero mutation of immutable `Question` rows or canonical keys.** Compatible with least-privilege PostgreSQL `orbit_runtime` (`INSERT`/`SELECT`). |
| Full-Syllabus 180-Q Baseline | [study/mock_service.py](file:///Users/amaan/Developer/NEET-AI/study/mock_service.py) / [study/mock_views.py](file:///Users/amaan/Developer/NEET-AI/study/mock_views.py) | Reuses `MockExamSession` with `baseline_diagnostic_180_provisional` blueprint (`45P / 45C / 90B`, `180 min`, `+4/-1/0`, max `720`). Strictly raises `InsufficientSupplyError` rather than silently shortening below `180`. |
| Deep Analytics & Report Endpoints | [study/analytics_views.py](file:///Users/amaan/Developer/NEET-AI/study/analytics_views.py) / [study/templates/analytics.html](file:///Users/amaan/Developer/NEET-AI/study/templates/analytics.html) | `GET /analytics/` (full-mock trend, PCB, Chemistry sub-branches, Botany/Zoology) and `POST /report-question/`. |
| Existing Engines (Preserved) | `mastery.py`, `diagnostics.py`, `planner.py`, `journey_v2.py`, `historical_learning.py`, `pyq_engine.py`, `brain.py` | Unchanged authority for scheduling blocks, independent evidence, workspace gates (`Demo` / `Preview` / `Reviewed`), and historical weighting (`cap <= 0.15`, zero double-counting). |

## 3. UI Entry Points Wired
- **`/` (`Today`):** Shows `orchestrator_decision` backlog recovery alert when ≥3 consecutive days are missed.
- **`/progress/`:** Adds `Deep Analytics →` link to `/analytics/` while preserving `/learning/` review flow.
- **`/onboarding/diagnostic/`:** Adds optional **`Mandatory 180-Q Baseline Diagnostic (45P / 45C / 90B · 180 min) →`** action (Preview workspace).
- **`/mocks/`:** Adds `baseline_180` option in the targeted test selector.
- **`/mocks/<id>/result/`:** Adds collapsed `<details>` `"Report issue with this question"` form posting to `/report-question/`.

## 4. Security & Isolation Guarantees
- Every read and write is scoped strictly to `request.user` and resolved `workspace`.
- `Demo`, `Preview`, and `Reviewed` remain separated; zero specialist approvals are fabricated (`Approved = 0`).
- Zero PostgreSQL `orbit_runtime` privilege widening required.
- Zero external API calls (`external_ai_used = False`, `external_ai_cost_inr = 0`).
