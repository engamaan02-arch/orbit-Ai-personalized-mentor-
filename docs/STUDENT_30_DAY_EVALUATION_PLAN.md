# 30-Day Real-Student Pilot Evaluation Plan

Date: 30 December 2026  
**Honesty note:** No real-student NEET score improvement has been demonstrated yet. This plan defines how to measure Orbit's actual effectiveness ethically during the closed two-student pilot (isolated from Amaan's QA account).

---

## 1. Days 1–3 — Baseline Capture (Zero Coaching Bias)
- Provision student account (`email_verified=False`, non-staff, `preview_enabled=True` only with explicit pilot acknowledgment of unverified `Pending` content).
- Complete 9-step onboarding: profile, prior NEET attempts, chapter-wise self-confidence mapping, capacity & rest days.
- Complete **one full-length 180-Q baseline mock** (record exact Physics/Chemistry/Biology subtotals, accuracy, high-confidence misses, guessing rate, and time spent).
- Freeze baseline snapshot in `BaselineReportSnapshot` — do NOT alter or reset later.

## 2. Days 4–24 — Autonomous Daily Learning Loop
- Track daily **adherence** (`planned_minutes` vs `completed_minutes`), **skipped days**, and **coaching backlog** without punishing rest days.
- Follow the evidence-driven loop:
  1. Missed mock/diagnostic concepts → `/brain/?concept=<id>` targeted teaching
  2. Fresh independent practice (`/practice/`) — never count previously exposed families as mastery
  3. Corrective retest (`Retest`) using unseen family
  4. Delayed retention check (`Retention`) ≥ 7 days later
- Run **1 full-length mock per week** (Weeks 1, 2, 3 — easily within our verified `10` consecutive fresh full-mock pool!).

## 3. Days 25–30 — Post-Pilot Outcome Measurement
- Complete **End-of-Month fresh 180-Q mock** (zero overlapping families with Days 1–24 mocks!).
- Measure **strictly objective metrics**:
  - **Fresh independent accuracy delta** (by subject & chapter)
  - **Delayed retention pass rate** (≥ 7-day lag on previously missed concepts)
  - **High-confidence error reduction** (calibration improvement)
  - **Mock score trend** (reported as descriptive range, never a NEET 2027 prediction)
  - **Weekly study adherence & burnout check** (qualitative student feedback)

## 4. Stop / Revise Triggers
- **Stop using any concept note or question immediately** if the student spots an academic error or ambiguous answer key → mark `Quarantined` / log in `Mistake` & reviewer backlog.
- **Adjust capacity downward** whenever 2 consecutive weeks show `< 65%` adherence.
- **Never claim mastery** until independent transfer + delayed retention pass on unseen families.
