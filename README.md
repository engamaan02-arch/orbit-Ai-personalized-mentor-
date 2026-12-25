<div align="center">
  <img src="docs/assets/orbit-banner.svg" alt="Orbit — The Intelligent NEET Preparation System" width="100%" />
  <h1>Orbit · NEET 2027</h1>
  <p><strong>Turn every mistake into evidence. Turn evidence into the next best learning action.</strong></p>
  <p><img src="docs/assets/orbit-status.svg" alt="Python 3.14 · Django 5.2 · SQLite · Phase 3A · 53 recorded tests passed" width="790" /></p>
  <p>Private local pilot · Evidence-driven learning · AI integration planned</p>
  <p><a href="#overview">Overview</a> · <a href="#features">Features</a> · <a href="#architecture">Architecture</a> · <a href="#roadmap">Roadmap</a> · <a href="#screenshots">Screenshots</a> · <a href="#getting-started">Getting Started</a></p>
</div>

---

## Overview

**Orbit is an adaptive preparation ecosystem being built for one NEET 2027 learner.** Instead of treating preparation as a collection of lectures and test scores, Orbit connects assessment, mistakes, corrective work and independent evidence of retention.

The long-term vision is a unified workspace that understands what a student knows, identifies what remains uncertain, recommends targeted learning and adapts preparation to the available time. Today, Orbit is a deterministic Django pilot; its future AI mentor and retrieval-grounded intelligence are not yet operational.

> Phase 3A engineering acceptance is recorded as passed on disposable data. Academic acceptance and the personal database upgrade remain pending. Phase 3B is paused.

## The problem

| Preparation challenge | Orbit's design response |
| --- | --- |
| Fragmented resources | A unified learning workspace (planned resource integration) |
| Generic preparation | Evidence-based concept prioritization |
| Repeated mistakes | Persistent issue-specific correction history |
| Unclear chapter weaknesses | Concept evidence today; richer knowledge mapping planned |
| Inefficient revision | Fresh retests and delayed retention checks |
| Unrealistic schedules | Daily capacity overrides and recovery planning |
| Unreliable readiness estimates | Independent evidence; calibrated readiness planned |
| Uncertainty about what to study next | A prioritized next-action queue |

## The Orbit learning loop

```mermaid
flowchart LR
    D[Diagnose] --> L[Learn] --> P[Practice] --> A[Analyze]
    A --> C[Correct] --> T[Retest] --> R[Retain] --> X[Adapt]
    X --> D
    classDef core fill:#064e3b,stroke:#34d399,color:#ffffff
    class D,L,P,A,C,T,R,X core
```

Orbit is designed to go beyond delivering lectures, questions or chatbot answers. A wrong answer can create a persistent issue, lead to corrective work and trigger an independent retest using a fresh question family. An unguessed correct retest can schedule a delayed check. Guided practice is not counted as independent mastery. Unknown concepts remain unknown rather than receiving invented confidence scores.

## Features

**Implemented** = working scoped capability; **Partial** = broader requirement unfinished; **Planned** = not operational; **Blocked** = prerequisite unavailable. Status is based on the [feature tracker](docs/FEATURE_TRACKER.md) and [recorded tests](docs/TESTING.md).

| Capability | Status | Current boundary |
| --- | --- | --- |
| Adaptive knowledge assessment | Partial | Rule-based one-item selection and evidence |
| Three-day diagnostic | Partial | Short demo checks and resume; full diagnostic pending |
| Academic knowledge graph | Planned | Three concept IDs; prerequisite graph pending |
| Intelligent daily planner | Partial | Capacity, buffer, reset and next action |
| Mistake analysis | Partial | Issue-specific history and confirmed causes; full analytics pending |
| Corrective learning loop | Implemented | Exercises, fresh retests and persistent outcomes |
| Spaced revision and retention | Partial | Delayed checks and configurable intervals |
| Verified question bank | Blocked | Review infrastructure works; no rights-cleared reviewed academic inventory |
| Question versioning | Implemented | Stable identities, provenance and historical versions |
| Academic review workflow | Implemented | Staff decisions, source gates and publication |
| Answer correction and automatic regrading | Implemented | Staff-confirmed corrections, audited synchronous replay |
| Independent mock examinations | Partial | Reserved independent items and manual external mock records; no full timed papers |
| Personal AI mentor | Planned | Runtime AI offline |
| Grounded doubt solving | Planned | Retrieval and evaluation gates pending |
| Learning resource integration | Blocked | Reviewed segments and PW authorization unavailable; YouTube integration not started |
| Performance analytics | Partial | Independent counts, progress and manual mock history |
| Exam readiness tracking | Planned | No validated score projection or official scoring |
| Deadline-aware preparation | Partial | Target and capacity foundations; full calendar and adaptive planning pending |

### Three isolated workspaces

| Demo | Reviewed | Independent |
| --- | --- | --- |
| Unverified sample questions | Staff-approved eligible inventory | Reserved single-item independent checks |
| For demonstrating the workflow | Empty until permitted material is reviewed | Full mock assembly remains pending |

## Architecture

```mermaid
flowchart TB
    subgraph Current[Current local application]
        U[Student workspace] --> V[Django views and authentication]
        S[Staff administration] --> B[Bank views]
        V --> E[Assessment and mistake engine]
        B --> I[Import and validation]
        B --> C[Content review and eligibility]
        B --> R[Correction and regrading]
        I --> C
        E --> DB[(SQLite)]
        C --> DB
        R --> DB
        V --> DB
    end
    subgraph Future[Planned extensions - not operational]
        AI[AI orchestration] --> RAG[Grounded retrieval and mentor]
        AI --> KG[Academic knowledge graph]
        KG --> AP[Adaptive planning]
    end
    E -. future evidence interface .-> AI
    classDef live fill:#064e3b,stroke:#34d399,color:#ffffff
    classDef planned fill:#334155,stroke:#94a3b8,color:#ffffff,stroke-dasharray:5 4
    class U,V,S,B,E,I,C,R,DB live
    class AI,RAG,KG,AP planned
```

- **Student workspace:** Django templates, forms and JavaScript for assessment, confidence, review, progress and autosave.
- **Django backend:** Authentication, owner-scoped access, CSRF protection and transaction boundaries.
- **Assessment and mistake engine:** `study/engine.py` derives queues and grades canonical option identities; issue-specific outcomes support corrective work.
- **Content validation:** `validation.py` and `imports.py` enforce structural rules, bounded imports and duplicate screening; `content.py` owns review and eligibility.
- **Regrading:** `regrade.py` previews impact, records corrections and reconciles affected evidence transactionally.
- **Database:** SQLite stores attempts, question versions, review events and learning history.
- **Future AI orchestration:** Grounded mentor, knowledge graph and adaptive planning behind evaluation gates; no external AI service is currently required.

Read [architecture](docs/ARCHITECTURE.md), [database schema](docs/DATABASE_SCHEMA.md) and [planned AI architecture](docs/AI_ARCHITECTURE.md).

## Technology stack

| Technology | Role |
| --- | --- |
| Python 3.14 | Tested local runtime; deterministic learning logic |
| Django 5.2.20 | Backend, ORM, templates, authentication and admin |
| SQLite | Local persistent database |
| HTML / CSS / JavaScript | Student and staff interfaces, autosave and conflicts |
| KaTeX 0.16.47 | Vendored local mathematical and chemical rendering |
| Playwright 1.66.1 | Optional headless Chrome regression checks |
| Ruff 0.17.8 | Python lint and formatting |

PostgreSQL, background jobs, retrieval infrastructure and model providers are future considerations, not current dependencies.

## Screenshots

Existing repository captures from the Demo workspace; these are not newly generated screenshots or evidence of real learner usage.

| Today dashboard | Assessment interface |
| --- | --- |
| <img src="docs/assets/screenshots/today.png" alt="Demo dashboard with next action and daily capacity" width="100%" /> | <img src="docs/assets/screenshots/quiz.png" alt="Unverified demo quiz with confidence selector" width="100%" /> |

Additional genuine captures pending: mistake notebook, corrective workflow, progress, question administration, academic coverage and mobile interface. No fabricated mockups are used.

## Engineering highlights

- Stable question identities, canonical options and immutable delivered-version history.
- Deterministic grading with stable per-attempt shuffled display order.
- Transactional, retry-safe correction and regrading with historical audit records.
- Persistent issue-specific correction, recurrence and delayed-check outcomes.
- Fresh-family isolation and separation of demonstration, reviewed and independent evidence.
- Serialized autosave, stale-revision rejection and explicit conflict comparison.
- Disposable migration rehearsals, backup restoration and regression tests.
- Batched queue reads and measured query optimization.

### Recorded verification

| Suite | Recorded result (26 December 2026) |
| --- | --- |
| Django | 50 passed |
| Playwright / Chrome | 3 passed |
| Total | 53 passed, 0 failed |
| Django checks, migration drift, Ruff, JavaScript syntax | Passed |

These are historical Phase 3A results from [TESTING.md](docs/TESTING.md), not a fresh CI run or production certification.

### Performance evidence

Synthetic, in-memory SQLite benchmark; single local run, one concept. Cells show elapsed time / SQL queries.

| Question versions | Search page 2 | Coverage | Reviewed queue |
| ---: | ---: | ---: | ---: |
| 100 | 10.6 ms / 9 | 5.7 ms / 24 | 2.4 ms / 4 |
| 1,000 | 9.7 ms / 9 | 6.5 ms / 24 | 2.5 ms / 4 |
| 10,000 | 10.9 ms / 9 | 27.4 ms / 24 | 5.0 ms / 4 |

The largest fixture inserted 9,000 new rows in 1.083 s. Earlier Today query counts improved from 14/68 to 13/13 for 3/30 concepts. These measurements do not establish concurrent throughput, production latency or mass-regrading performance.

## Roadmap

| Milestone | State |
| --- | --- |
| Project foundation and private accounts | Completed (local scope) |
| Assessment and corrective learning | Core demo loop completed; broader scope partial |
| Technical audit and reliability | Recorded audit completed |
| Academic content engine / Phase 3A | Engineering acceptance completed |
| Phase 3A.1 migration and reviewed-content acceptance | Pending authorization and permitted inventory |
| Academic knowledge graph | Planned |
| Intelligent three-day diagnostic | Partial foundation; expansion planned |
| Mastery and retention intelligence | Partial foundation; expansion planned |
| Adaptive planning | Partial capacity foundation; expansion planned |
| AI mentor and RAG | Planned, offline |
| Learning resource integration | Blocked / planned |
| Advanced mock intelligence | Planned; single-item foundation exists |
| UI/UX refinement | Ongoing pilot work; broader acceptance pending |
| Private deployment | Planned |

Phase 3B is paused. See [development roadmap](docs/DEVELOPMENT_ROADMAP.md) and [progress log](docs/PROGRESS.md) for the authoritative sequence.

## Repository structure

```text
.
├── config/                 # Django settings, routes and entry points
├── docs/                   # Product and engineering documentation
│   └── assets/             # Branding and existing screenshots
├── examples/               # CSV and JSON import examples
├── study/
│   ├── management/         # Local setup and import commands
│   ├── migrations/         # Schema evolution through 0005_content
│   ├── static/             # CSS, JavaScript and local KaTeX
│   ├── templates/          # Student and staff views
│   ├── templatetags/       # Template rendering helpers
│   ├── models.py           # Persistent learning and content records
│   ├── engine.py           # Queue selection and grading
│   ├── views.py            # Student request handling
│   ├── admin.py            # Administrative configuration
│   ├── bank_views.py       # Staff content workflows
│   ├── content.py          # Review decisions and inventory
│   ├── imports.py          # Bounded content ingestion
│   ├── validation.py       # Structural and duplicate checks
│   ├── regrade.py          # Correction and evidence replay
│   ├── benchmark.py        # Isolated synthetic measurements
│   └── tests.py            # Regression suite (plus test_content.py,
│                           # test_upgrade.py and browser_checks.py)
├── AGENTS.md               # Engineering constraints
├── manage.py
├── requirements.txt
├── requirements-browser.txt
└── ruff.toml
```

## Getting started

### New empty database only

Tested with Python 3.14 on macOS. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py create_student
python manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/> as `student` with the password chosen at setup. On subsequent launches only activate the environment and start the server. Reset a forgotten password with `python manage.py changepassword student`. For a separate staff account use `python manage.py createsuperuser`, then visit `/admin/`.

No shared passwords. Local signing key and database are ignored by Git. Shell environment variables override defaults; see `.env.example` if present in your local checkout. There is no automatic dotenv loading.

### Existing database — do not reseed

**Phase 3A requires `study.0005_content`. The last recorded personal schema is `0004`.** Stop older servers, obtain explicit upgrade authorization, and follow the [backup, restore and migration procedure](docs/DEPLOYMENT.md). Do not run new code on the previous schema or reset/reseed a personal workspace.

### Try the learning loop

In a disposable demo workspace, set free minutes, choose Physics, answer incorrectly and submit with confidence. Add a cause in Review, complete the suggested exercise and try a fresh independent retest. A correct unguessed retest schedules a check in three calendar days by default. Optional guided practice never closes an issue. Use Edit cause & note to distinguish a different cause or separate tracking.

### Staff question bank

After migration, visit `/admin/study/question/` as a separate administrator. Create concepts and sources, add a draft or upload a file, inspect warnings and record a human review. Select Reviewed in the student workspace; unavailable inventory stays empty.

For test and browser commands see [verification](docs/TESTING.md). Never use private learner data for rehearsals.

## Documentation

| Guide | Purpose |
| --- | --- |
| [Product requirements](docs/PRODUCT_REQUIREMENTS.md) | Product scope and boundaries |
| [Master blueprint](docs/NEET_2027_Master_Blueprint.pdf) | Original proposed system |
| [Product review](docs/NEET_2027_Product_Review.pdf) | Pilot priorities |
| [Architecture](docs/ARCHITECTURE.md) · [AI architecture](docs/AI_ARCHITECTURE.md) | Current and future design |
| [Database schema](docs/DATABASE_SCHEMA.md) | Persistence model |
| [Content engine](docs/CONTENT_ENGINE.md) · [Content sources](docs/CONTENT_SOURCES.md) | Workspaces and rights |
| [Import guide](docs/QUESTION_IMPORT_GUIDE.md) · [Review workflow](docs/CONTENT_REVIEW_WORKFLOW.md) | Authoring and approval |
| [Regrading](docs/REGRADING.md) | Corrections and replay |
| [Testing](docs/TESTING.md) · [Deployment](docs/DEPLOYMENT.md) | Verification and safe operations |
| [Progress](docs/PROGRESS.md) · [Feature tracker](docs/FEATURE_TRACKER.md) | Recorded implementation status |
| [Known issues](docs/KNOWN_ISSUES.md) · [Decisions](docs/DECISIONS.md) | Constraints and trade-offs |

## Privacy and academic integrity

Orbit is a private development pilot, not a public production service. Demo questions are unverified and must not be treated as validated academic material. Human review and source flags do not themselves establish copyright permissions. Restricted coaching materials, NCERT content and examination papers must not be imported without appropriate rights. Official NEET 2027 rules must be independently verified. Runtime AI is offline; future model outputs require grounding and evaluation. Keep credentials, databases, exports and student records private. Orbit does not guarantee examination scores, rank or selection.

## Creator

<div align="center">
  <img src="docs/assets/orbit-logo.svg" width="76" alt="Orbit logo" />
  <h3>Mohd Amaan Abrar</h3>
  <p><strong>Creator &amp; Developer of Orbit</strong></p>
  <p>Building intelligent, evidence-driven learning systems.</p>
  <p><a href="https://github.com/engamaan02-arch">GitHub · engamaan02-arch</a></p>
</div>

---

<div align="center"><sub>ORBIT · One student. One adaptive system. Every concept matters.</sub></div>
