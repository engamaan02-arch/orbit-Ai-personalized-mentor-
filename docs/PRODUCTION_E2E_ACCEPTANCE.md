# Production E2E Acceptance (PostgreSQL 17.12 + Real Portable Assets)

**Date:** 29 December 2026 (IST)  
**Backend Tested:** Local PostgreSQL `17.12` (`orbit_lab`) loaded with exported `11,518`-question `academic_pack.json` and portable `intelligence/data/` (`6` JSON files, zero `.audit/` dependency).

## Automated Suites (Zero Failures, Zero Skipped)
- **Full SQLite Django suite:** **`364 / 364 PASSED`** (`34.409 s`) — includes `study.test_graph`, `study.test_upgrade` (0001 → 0014), `study.test_journey_auth`, `study.test_journey_v2`, `study.test_phase485`, `study.test_phase50_prod`, and all `intelligence` suites.
- **Full PostgreSQL `17.12` Django suite:** **`364 / 364 PASSED`** (`46.923 s`).
- **PostgreSQL `17.12` `intelligence.orbit10k_checks`:** **`1 / 1 PASSED`** (`1.226 s`, `peak_rss: 142 MB`).
- **JS syntax checks:** `4 / 4` (`confidence.js`, `math.js`, `orbit-ui.js`, `quiz.js`) `node --check` OK.
- **Ruff check:** `0` errors across all modified/new modules.
- **Static build:** `collectstatic --noinput --dry-run` (`203` static files).

## PG 17.12 New-Student E2E Probe Results
- Invite registration (`invite_only`, `is_staff=False`, `is_superuser=False`, invite consumed) → **PASSED**
- Single-use email verification (`email_verified=True`) → **PASSED**
- Pre-grant denial (`/preview/` `403`, `/historical/` `403`) → **PASSED**
- Post-grant Preview access (`/preview/` `200`, `/historical/` `200`) → **PASSED**
- All 9 onboarding/product routes (`200` on profile, attempts, confidence, diagnostic, baseline, target, capacity, roadmap, dashboard `/`) → **PASSED**
- AI Brain (`/brain/`) dropdown options: **`289`** (all 265 concepts + modes/depths) → **PASSED**
- Learn concept page (`/map/nmc-2026-map2/ohm/`): **`200`** with portable formulas/misconceptions/historical profile → **PASSED**
- Cross-account isolation (`p50_bob` gets `403` on `/preview/` and `/historical/`) → **PASSED**
- Unauthenticated `/healthz/`: **`200 {"status": "ok"}`** → **PASSED**
- *Note:* Full persisted `PreviousNeetAttempt`, `ChapterConfidence`, `DiagnosticSession`, `BaselineReportSnapshot`, and `StudyPlan` creation assertions are verified by `study.test_journey_v2` inside both `364/364` suites.
- *Safari / iOS WebKit:* Not tested on real Safari/iOS WebKit hardware in this turn; prior Chromium/Chrome mobile (`390×844`) & desktop (`1440×900`) checks passed with `overflow=False`. Live online URL E2E awaits deployment.
