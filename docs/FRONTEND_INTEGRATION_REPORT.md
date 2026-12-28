# Orbit NEET 2027 — Frontend Integration Report

**Date:** 29 December 2026

## Navigation Architecture & Active-Route Mapping

| Sidebar Section | Destination | URL | Active Prefix Routes (`orbit-ui.js`) | Role |
|---|---|---|---|---|
| Study | Overview | `/` | `/` | Student |
| Study | AI Tutor | `/brain/` | `/brain/`, `/mentor/` | Student |
| Study | Learn | `/map/` | `/map/` | Student |
| Study | Practice | `/practice/` | `/practice/`, `/quiz/`, `/start/` | Student |
| Track | Mock Tests | `/diagnostics/` | `/diagnostics/` | Student |
| Track | Planner | `/planner/` | `/planner/`, `/coaching/` | Student |
| Track | Revision | `/review/` | `/review/`, `/mistake/`, `/learning/`, `/revise/` | Student |
| Track | Analytics | `/progress/` | `/progress/` | Student |
| Account | Settings | `/settings/` | `/settings/`, `/mock/` | Student |
| Staff | Question Bank AI | `/qi/` | `/qi/` | Staff only (`user.is_staff`) |
| Staff | Historical NEET | `/historical/` | `/historical/` | Staff only |
| Staff | Source Lab | `/ai/` | `/ai/` | Staff only |
| Staff | Admin | `/admin/` | `/admin/` | Staff only |

## Unified Sub-Page Tabs
- **AI Tutor:** `Ask Orbit` (`/brain/`) ↔ `Sessions & Memory` (`/mentor/`)
- **Planner:** `Schedule` (`/planner/`) ↔ `Coaching & Homework` (`/coaching/`)
- **Revision:** `Mistake Notebook` (`/review/`) ↔ `Retention Schedule` (`/learning/`)

## Backend Preservation Verification
- Zero view signatures, URL routes, form field names, CSRF tokens, or model schemas were changed.
- All 16 authenticated routes return HTTP `200 OK` on disposable fixture DB (`qa_settings.py`).
- `orbit-ui.js` remains strictly **zero `innerHTML`** (uses `document.createElementNS` for SVG Sun/Moon icons).
- `study/templates/action.html` preserves separate CSRF-protected forms for Retest (`completed` checkbox required) and Optional Guided Practice via `form="guided-<concept_pk>"`.

## Browser Compatibility & Static Caching Note
- Every CSS and JS include now appends `?v=20261229-ui2` so Safari and Chrome invalidate stale cached pre-Phase-6 assets immediately.
- Standard `backdrop-filter` includes `-webkit-backdrop-filter` for Safari.
- Respects `prefers-color-scheme` on first visit, persists explicit user toggle in `localStorage("orbit_theme")`, and respects `prefers-reduced-motion`.
