# Orbit NEET 2027 — Private Pilot Readiness Report

Date: 30 December 2026  
Decision: **READY FOR CLOSED TWO-STUDENT PRIVATE PILOT (Preview Workspace Only, ₹0 Spend)**  
Public Academic Launch: **BLOCKED** pending specialist academic review & official historical key/rights verification.

---

## 1. Infrastructure & Security Readiness (`VERIFIED`)
- **Hosting:** Render Free (`https://orbit-ai-personalized-mentor.onrender.com`, Frankfurt, ₹0, no credit card, Gunicorn `1w×4t`, WhiteNoise).
- **Database:** Live Supabase PostgreSQL `17.12` + `pgvector 0.8.2`, TLS `verify-full`, schema `orbit`, **`66` tables, `36` migrations (`study.0015_mock_engine`)**.
- **Least-privilege `orbit_runtime`:** `auth_user` `INSERT` revoked (`SELECT`, `UPDATE[last_login, password]` only); `study_mockblueprint` `SELECT` only; `study_mockexamitem` `INSERT, SELECT` only; `study_mockexamsession` & `study_mockexamresponse` `INSERT, SELECT, UPDATE` (no `DELETE`/DDL). All forbidden ops verified **`OK_DENIED`** live.
- **Offline AI & Zero Spend:** `ORBIT_AI_MODE=offline`, `ORBIT_AI_STOP=0`, `ORBIT_AI_EMBEDDING=1`, `ORBIT_AI_VECTOR=portable` — Groq & Gemini hard-blocked `unapproved` in `production`, **₹0 spend**.
- **Isolation & Safety:** `config/test_guard.py` blocks accidental test runs against personal `db.sqlite3` or live Supabase; `PROTECTED_MISMATCHES=0` on SQLite and `EXACT_MATCH` across all 5 protected student tables on Supabase.
- **Memory & Speed:** True 180-answer Chrome mock E2E peaked at **`251.1 MB`** RSS (`< 512 MB` Render Free limit), `/save/` `avg=4.67 ms`, `submit=191.6 ms`.

## 2. Exam Pattern Status (Provisional Notice)
- Official **NEET (UG) 2027 Information Bulletin** has **NOT yet been published** on `nta.ac.in` / `neet.nta.nic.in`.
- Orbit's full mock blueprint (`180` compulsory MCQs: `45` Phy + `45` Chem + `90` Bio, `180` min, `+4/-1/0`, max `720`) stays explicitly labeled **Provisional**.

## 3. Authentic Blockers Before Any Public / Approved Launch
1. **`0` specialist-approved academic questions** (all `11,438` substantive originals remain `Pending` inside authorized `Preview`).
2. **`0` verified official NTA/CBSE final answer keys** & `rights_verified=False` across all `18` owner-supplied PDFs (`0` playable historical PYQs, `0` complete eligible papers).
3. **Remaining content gaps:** `17` `zero_Diagnostic`, `34` `zero_Retest`, `66` `zero_Retention`, `35` `zero_Practice` (after rehearsed `15` fill), `228` thin explanations (`<40` chars), `268` docs lacking explicit worked-example headings, Hindi-language draft notes.
4. **Post-deploy live browser smoke:** Must be executed on Render after owner pushes `main`.
5. **Deferred Email Delivery:** Brevo deferred for the closed 2-student pilot (`ORBIT_REQUIRE_EMAIL_VERIFICATION=0`); account provisioning uses administrator-only `create_student`.

## 4. Exact Consolidated Release Sequence
1. Review & commit all pending Phase 51 files (commands provided in final handoff).
2. Push `main` → wait for Render build & deploy (`healthz` `200`).
3. Log in with **isolated QA test account** (NOT Areeba's real prep account) → verify `/mocks/`, `/pyq/`, `/brain/`, `/practice/`, `/map/`, `/planner/`.
4. Begin the 30-day pilot evaluation protocol ([STUDENT_30_DAY_EVALUATION_PLAN.md](STUDENT_30_DAY_EVALUATION_PLAN.md)).
