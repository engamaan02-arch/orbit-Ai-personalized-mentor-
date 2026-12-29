# Study Capacity Engine (`study/journey_v2.py`)

- **Coaching anti-double-counting:** Asks explicitly for self-study hours **excluding coaching classes**.
- **20% sustainable buffer:** `usable_hours = gross_hours × 0.80` (consistent with `study.planner`).
- **Scenarios generated:** `3, 4, 5, 6, 7, 8 hr/day` plus optional custom weekday/weekend schedule with rest days deducted.
- **Allocation split:** Learn `42%` · Practice `28%` · Revision `18%` · Mock & Analysis `12%`.
- **Feasibility classification:** `Low` risk (`>= 1.15×` workload), `Moderate` (`0.90–1.14×`), `High` (`< 0.90×`, triggers explicit trade-off warning).
