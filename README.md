<div align="center">
  <img src="docs/assets/orbit-banner.svg" alt="Orbit — The Intelligent NEET Preparation System" width="100%">
  <h1>Orbit · NEET 2027</h1>
  <p><strong>One student. One adaptive system. Every concept matters.</strong></p>
  <p>An evidence-driven learning workspace for a private NEET preparation pilot.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.14-12332d?style=flat-square&logo=python&logoColor=white" alt="Python 3.14">
    <img src="https://img.shields.io/badge/Django-5.2-0b7256?style=flat-square&logo=django&logoColor=white" alt="Django 5.2">
    <img src="https://img.shields.io/badge/SQLite-local-17645e?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
    <img src="https://img.shields.io/badge/KaTeX-local-18847d?style=flat-square" alt="KaTeX">
    <img src="https://img.shields.io/badge/Phase-4A%20engineering%20tested-217a55?style=flat-square" alt="Phase 4A engineering tested">
    <img src="https://img.shields.io/badge/last%20verified-127%20passed%20%7C%200%20failed-149e78?style=flat-square" alt="127 tests passed, zero failed in last recorded run">
  </p>
  <p>
    <a href="#overview">Overview</a> · <a href="#features">Features</a> · <a href="#architecture">Architecture</a> ·
    <a href="#roadmap">Roadmap</a> · <a href="#screenshots">Screenshots</a> · <a href="#getting-started">Getting started</a>
  </p>
</div>

> **Current boundary** · Orbit runs locally with an unverified demonstration inventory. The [three-stage diagnostic engine](docs/DIAGNOSTIC_ENGINE.md) passed isolated engineering checks. The [learning profile and revision queue](docs/MASTERY_ENGINE.md) passed isolated engineering checks. The [adaptive planner](docs/ADAPTIVE_PLANNER.md) passed isolated engineering checks. The controlled personal upgrade through 0010 passed. No reviewed academic questions or runtime AI service are bundled.

## Overview

Orbit is a personal preparation system intended to understand what a student has actually demonstrated, identify gaps, assign focused work, and revisit learning after a delay. Its long-term vision is an integrated NEET workspace where assessments, mistakes, resources and planning inform one another. Today, a small private pilot exercises the core corrective loop and a reviewed-content publishing workflow.

### The problem

Preparation often spans disconnected lectures, notes, question banks and schedules. A student can repeat the same mistake while chapter-level gaps remain unclear. Revision slips, plans exceed available time, and practice scores lack comparable exam conditions. The hardest daily question remains practical: **what should I study next, and why?**

### The learning loop

Orbit is designed around evidence from attempts and follow-up checks, beyond delivering questions or chatbot replies. The current pilot implements a small subset of this journey. The complete cycle is the product direction.

```mermaid
flowchart LR
    D["Diagnose"] --> L["Learn"] --> P["Practice"] --> A["Analyze"]
    A --> C["Correct"] --> R["Retest"] --> T["Retain"] --> AD["Adapt"]
    AD --> D
    classDef live fill:#0d6451,stroke:#36c7a2,color:#fff
    classDef future fill:#15343b,stroke:#4b9a92,color:#fff
    class D,P,A,C,R,T live
    class L,AD future
```

## Features

**Implemented** means a working bounded feature. **Partial** means the workflow or evidence coverage is incomplete. **Planned** means it is outside the current code. **Blocked** needs academic material or permission.

| Capability | Status | Current scope |
| --- | --- | --- |
| Adaptive knowledge assessment | Partial | Rule-based concept evidence from independent attempts, limited to imported concepts |
| Three-stage diagnostic system | Implemented | Resumable baseline, reviewed investigation and confirmation tested with isolated fixtures. Academic pilot pending |
| Academic knowledge graph | Partial | [Versioned hierarchy and map](docs/KNOWLEDGE_GRAPH.md), reviewed dependency traversal and candidate 2026 taxonomy |
| Intelligent daily planner | Engineering tested | Daily scheduling, rolling roadmap, evidence changes and capacity limits |
| Mistake analysis engine | Partial | Scoped mistake records, student cause confirmation and recurrence |
| Corrective learning loop | Partial | Corrective task, fresh independent retest and delayed check in the demo flow |
| Spaced revision and retention checks | Partial | Policy-based intervals and revision queue tested on isolated fixtures. Longitudinal validation pending |
| Verified question bank | Blocked | Review and source gates exist, with no reviewed academic inventory |
| Question versioning | Implemented | Stable IDs, delivered versions and historical attempt links |
| Academic review workflow | Implemented | Staff preview, validation, provenance, approval and audit history |
| Answer correction and automatic regrading | Implemented | Preview, confirmation, transactional replay and grade history |
| Independent mock examinations | Planned | Reserved inventory protection exists, with no full exam delivery |
| Personal AI mentor | Planned | No runtime provider or model calls |
| Grounded doubt solving | Planned | Needs approved sources and AI evaluation |
| Learning resource integration | Planned | Resource workspace and approved segments are pending |
| Performance analytics | Partial | Practice, confidence, mistakes and external mock entry, with limited coverage |
| Exam readiness tracking | Planned | No validated readiness prediction |
| Deadline-aware preparation | Partial | Local capacity and target fields, optional exam horizon and provisional estimates |

## Architecture

```mermaid
flowchart TB
    U["Student browser"] --> UI["Django templates · CSS · vanilla JavaScript · KaTeX"]
    S["Staff Django Admin"] --> W["Content review and import"]
    UI --> V["Django views and authentication"]
    V --> E["Assessment and deterministic grading"]
    V --> M["Mistake and retention engine"]
    V --> W
    W --> C["Structural validation and duplicate screening"]
    W --> G["Versioned correction and regrading"]
    E --> DB[("SQLite · local development")]
    M --> DB
    C --> DB
    G --> DB
    V --> K["Knowledge map and prerequisite graph"] --> DB
    F["Future extensions · AI orchestration, RAG"] -. planned .-> V
    classDef planned fill:#263e46,stroke:#79aaa6,color:#f4fbf9,stroke-dasharray: 5 5
    class F planned
```

The frontend handles study and assessment interactions. Django owns authentication, authorization and server-side grading. The assessment engine stores attempts and concept evidence. Content validation screens structure and possible duplicates, while staff review controls academic approval. Mistake records link errors to corrective work. Regrading preserves the original answer and result while recording corrected outcomes. SQLite is the current source of truth. Future AI orchestration would interpret approved evidence and material, without overwriting grades.

### Stack

| Layer | Technology | Role |
| --- | --- | --- |
| Runtime | Python 3.14, Django 5.2 | Views, models, auth, admin and tests |
| Storage | SQLite | Local relational database and migrations |
| Interface | HTML, CSS, vanilla JavaScript | Responsive templates, autosave and navigation |
| Academic rendering | Local KaTeX 0.16.47 | Math and chemistry notation |
| Browser verification | Playwright, Chrome | Disposable desktop and mobile viewport workflows |
| Quality | Ruff | Python lint and format checks |

PostgreSQL, AI model APIs and retrieval infrastructure are **future options**, not installed runtime services.

## Screenshots

Screenshots below were captured with synthetic accounts and an isolated test database. Their questions are unverified demonstration content.

| Student workspace | Assessment and correction |
| --- | --- |
| ![Today dashboard](docs/assets/screenshots/today.png) | ![Quiz](docs/assets/screenshots/quiz.png) |
| ![Mistake review](docs/assets/screenshots/review.png) | ![Corrective result](docs/assets/screenshots/correct.png) |
| ![Progress](docs/assets/screenshots/progress.png) | ![Mobile Today](docs/assets/screenshots/mobile.png) |
| ![Question bank admin](docs/assets/screenshots/bank.png) | ![Academic coverage](docs/assets/screenshots/coverage.png) |

## Engineering highlights

- Stable question IDs and immutable delivered versions keep historical attempts traceable.
- Server-side deterministic grading, canonical answer identities and stable shuffled display order protect results.
- Transactional, idempotent correction updates grades, evidence and related mistakes while keeping a grade-change ledger.
- Question families prevent repeat exposure from counting as fresh independent evidence.
- Demo and reviewed workspaces keep unverified items out of academic readiness.
- Autosave supports refresh, network retry and stale response conflict handling.
- Disposable migration rehearsals and SQLite backup procedures protect personal records.
- A recorded query optimization held the Today view at **13 queries** in both three- and 30-concept fixtures.
- The Phase 4A run recorded **147 Django and eight Chrome tests passing**, zero failures. [Test details](docs/TESTING.md).

A single in-memory SQLite benchmark measured search page two at **10.9 ms / 9 queries**, coverage at **27.4 ms / 24 queries**, and reviewed selection at **5.0 ms / 4 queries** with 10,000 synthetic versions. This is a local measurement, without concurrent load or PostgreSQL. [Method and full results](docs/TESTING.md).

## Roadmap

| Milestone | Status |
| --- | --- |
| Project foundation and private accounts | Complete |
| Assessment and corrective learning pilot | Complete for bounded demo workflow |
| Technical audit and reliability fixes | Complete |
| Academic content engine and review workflow | Engineering complete, local migration verified |
| Academic knowledge graph | Implemented services, provisional mapping under review |
| Intelligent three-stage diagnostic engine | Engineering tested, academic acceptance pending |
| Mastery and retention intelligence | Engineering tested on synthetic evidence |
| Adaptive planning | Engineering tested, personal upgrade verified |
| AI mentor and retrieval-augmented generation | Planned |
| Learning resource integration | Planned |
| Advanced mock intelligence | Planned |
| UI/UX refinement | Ongoing |
| Private deployment | Planned |

**Phase 3A.1** verified the backup, restore, migration and local workflows. Academic acceptance still requires permitted material and independent human review. Phase 3B adds a [syllabus import and review workflow](docs/SYLLABUS_IMPORT_GUIDE.md).

## Repository structure

```text
NEET-AI/
├── config/                Django settings, URL routing and WSGI/ASGI
├── study/
│   ├── models.py           Academic and student records
│   ├── engine.py           Assessment, evidence and correction loop
│   ├── content.py          Inventory and workspace eligibility
│   ├── validation.py       Structural content checks
│   ├── imports.py          CSV and JSON preview and batch commit
│   ├── regrade.py          Controlled key corrections
│   ├── admin.py            Academic content administration
│   ├── bank_views.py       Staff import, coverage and review pages
│   ├── browser_checks.py   Chrome workflow checks
│   ├── tests.py            Core regression tests
│   ├── test_content.py     Content engine regression tests
│   ├── migrations/         Versioned database schema
│   ├── management/         Demo, account and import commands
│   ├── templates/          Student and staff pages
│   └── static/             CSS, JavaScript and local KaTeX
├── docs/                  Specifications, guides and project memory
│   └── assets/             Brand SVGs and synthetic screenshots
├── examples/              Import templates and demo examples
├── requirements.txt       Django and quality dependencies
└── manage.py              Django command entry point
```

## Getting started

**New, empty local database only.** Tested on macOS with Python 3.14. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py create_student
python manage.py runserver 127.0.0.1:8000
```

Open [localhost:8000](http://127.0.0.1:8000/) and sign in as `student` with the password chosen during setup. On later launches, activate the environment and start the server. Use `python manage.py changepassword student` if needed. For staff content review, create a separate local administrator with `python manage.py createsuperuser` and open [Django Admin](http://127.0.0.1:8000/admin/).

**Existing personal database.** Current code requires `study.0011_coaching`. Personal SQLite remains at `study.0010_adaptive_planner`. Use the isolated [coaching preview](docs/COACHING_ENGINE.md) until a separately authorized controlled upgrade. No provisional data was imported into the personal workspace. See [academic readiness](docs/ACADEMIC_VALIDATION.md). For an older database, stop the server and follow the [backup, restore rehearsal and migration guide](docs/DEPLOYMENT.md) before launching current code against existing records. Do not reset or reseed a personal workspace.

Environment variables override defaults. See [.env.example](.env.example). There is no automatic dotenv loading and no shared password. A local signing key and SQLite files are ignored by Git. Optional browser test dependencies are in [requirements-browser.txt](requirements-browser.txt). To try the demo loop, set available minutes, start a Physics diagnostic, select confidence, review a mistake, complete the suggested exercise and answer a fresh retest. [Verification guide](docs/TESTING.md).

## Documentation

| Area | Guide |
| --- | --- |
| Product requirements | [Product requirements](docs/PRODUCT_REQUIREMENTS.md) · [Original blueprint](docs/NEET_2027_Master_Blueprint.pdf) |
| Architecture and schema | [Architecture](docs/ARCHITECTURE.md) · [Database schema](docs/DATABASE_SCHEMA.md) |
| Content management | [Content engine](docs/CONTENT_ENGINE.md) · [Import guide](docs/QUESTION_IMPORT_GUIDE.md) · [Review workflow](docs/CONTENT_REVIEW_WORKFLOW.md) |
| Corrected keys and sources | [Regrading](docs/REGRADING.md) · [Content sources](docs/CONTENT_SOURCES.md) |
| Delivery and verification | [Roadmap](docs/DEVELOPMENT_ROADMAP.md) · [Feature tracker](docs/FEATURE_TRACKER.md) · [Testing](docs/TESTING.md) |
| Operations and status | [Deployment](docs/DEPLOYMENT.md) · [Progress](docs/PROGRESS.md) · [Known issues](docs/KNOWN_ISSUES.md) |

## Privacy and academic integrity

Orbit is a private development project. The bundled 24 demonstration questions are **unverified samples**. Reviewed academic practice requires permitted sources and human validation. Restricted educational content must not be imported without permission. Official NEET 2027 rules and dates require independent verification. Runtime AI integration remains planned. Student privacy and academic correctness guide the design. Orbit does not guarantee a score or selection.

---

<div align="center">
  <img src="docs/assets/orbit-logo.svg" alt="Orbit logo" width="56">
  <p><strong>Mohd Amaan Abrar</strong><br>Creator &amp; Developer of Orbit<br>Building intelligent, evidence-driven learning systems.</p>
  <a href="https://github.com/engamaan02-arch">GitHub</a>
</div>
