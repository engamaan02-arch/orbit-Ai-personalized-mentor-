# Proficiency Estimation Policy

**Date:** 29 December 2026

Maintains strict separation between:
1. **Self-reported confidence** (`ChapterConfidence`, `0–100` / `unsure` / `not_studied` / `unanswered`)
2. **Raw observed accuracy** (`correct / independent`)
3. **Difficulty-adjusted provisional performance** (`L1–L4`)
4. **Evidence-based proficiency band** (`Not assessed`, `Insufficient evidence`, `Foundation required`, `Developing`, `Retention not yet verified`, `Demonstrated proficiency`)
5. **Authoritative mastery state** (`study.mastery`)
6. **Long-term retention** (requires `>= 1` delayed retention check pass)

Immediate diagnostic success can never assign `Demonstrated proficiency`. Single-family repetitions never escape `Insufficient evidence`.
