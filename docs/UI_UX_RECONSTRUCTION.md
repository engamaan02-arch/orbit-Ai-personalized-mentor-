# Orbit NEET 2027 — UI/UX Reconstruction Report

**Date:** 29 December 2026  
**Scope:** Complete frontend reconstruction of Django templates, centralized CSS design system, progressive enhancement JS, cache-busting, and multi-viewport visual QA.  
**Data impact:** Zero schema migrations, zero changes to personal `db.sqlite3` or Supabase, `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, external AI spend `INR 0`.

## Confirmed Root Causes (Before Reconstruction)

1. **Missing cache-busting on static assets (`base.html`, `math.html`):**  
   `<link rel="stylesheet" href="{% static 'study.css' %}">` and `<script src="{% static 'orbit-ui.js' %}">` carried no version query string (`?v=...`). Safari served stale cached stylesheets lacking `.orbit-shell`, `.topbar`, `.sidebar`, `.side-nav`, and `.bottom-nav`, collapsing navigation into concatenated text (`TodayAsk OrbitPracticeReviewRevision`) and removing layout gutters.
2. **Global style leakage from `study/static/bank.css`:**  
   Loaded after `study.css` globally via `math.html`, `bank.css` redefined `.switch` and hardcoded light-mode colors (`#879d94`, `#dff4eb`, `#075849`, `#096657 !important`).
3. **Invisible warning banner & nested `<main>` on `historical/dashboard.html`:**  
   Hardcoded `background:#fffbeb` inherited dark-mode light text (`#f1f5f9`), making the `no_data` academic honesty notice unreadable (~1:1 contrast). It also nested `<main>` inside `base.html`'s `<main>`.
4. **Fragmented navigation & sub-route active matching:**  
   16 flat text-only links scattered across Primary/Workspace without icons, workspace dot badge, or user footer card. `orbit-ui.js` only matched exact `href === location.pathname`, failing sub-routes (`/mentor/`, `/quiz/...`, `/map/...`, `/learning/...`, `/coaching/...`).
5. **Disconnected AI Tutor & Planner workflows:**  
   `/brain/` and `/mentor/` felt like two separate apps with redundant link buttons; `/planner/`, `/coaching/`, `/review/`, and `/learning/` used scattered inline `·` text-link bars.
6. **Input focus double-border:**  
   `outline: 2.5px solid var(--accent-2)` combined with `border-color: var(--accent)` produced a jarring double-colored box on focused form controls.

## Reconstruction Changes

- **Cache-busting & meta hygiene:** Added `?v=20261229-ui2` to all local CSS/JS asset references and `<meta http-equiv="Cache-Control" content="no-cache">` in `base.html`.
- **Unified App Shell (`base.html` + `study.css` + `orbit-ui.js`):**
  - Persistent `256px` left sidebar on desktop (`>= 960px`) with inline SVG icons, grouped `Study / Track / Account / Staff` sections, and user avatar footer card.
  - Sticky translucent `60px` topbar with dynamic page title (hidden cleanly on mobile `< 960px` to preserve space), workspace indicator dot badge (`Demo` / `Reviewed` / `Independent`), SVG Sun/Moon theme toggle (built with `createElementNS`, zero `innerHTML`), and Sign out action.
  - Accessible mobile slide-over drawer with blurred backdrop overlay, close button, Escape-to-close, body scroll lock, and 5-item fixed bottom nav (`Overview`, `AI Tutor`, `Learn`, `Practice`, `Revision`) with safe-area inset padding.
  - Sub-route prefix matching in `orbit-ui.js` (`aria-current="page"`).
- **Consolidated Cross-Module Workflows:**
  - **AI Tutor** (`/brain/` & `/mentor/`): unified underline tab bar (`Ask Orbit` | `Sessions & Memory`).
  - **Planner** (`/planner/` & `/coaching/`): unified underline tab bar (`Schedule` | `Coaching & Homework`).
  - **Revision** (`/review/` & `/learning/`): unified underline tab bar (`Mistake Notebook` | `Retention Schedule`).
- **Scoped `bank.css`:** Strictly confined staff admin styles inside `.orbit` and KaTeX rules, removing global `.switch` leakage.
- **Reconstructed Templates:** `base.html`, `math.html`, `home.html`, `form.html`, `action.html`, `brain.html`, `mentor.html`, `planner.html`, `coaching.html`, `coaching_entry.html`, `learning.html`, `learning_card.html`, `map/index.html`, `map/detail.html`, `diagnostics.html`, `diagnostic_stage.html`, `diagnostic_report.html`, `quiz.html`, `result.html`, `qi/dashboard.html`, `qi/detail.html`, `historical/dashboard.html`, `ai_lab.html`.
- **Bug Fix:** Fixed eager `VariableDoesNotExist` template lookup in `base.html` workspace badge (`{% if workspace %} ... {% elif mode %} ... {% elif request.session.workspace %} ... {% else %}Demo{% endif %}`).
- **Honesty Preserved:** Zero fake percentages, streaks, readiness gauges, or countdowns; Demo vs Reviewed vs Independent boundaries and `0` approved academic questions remain transparent everywhere.
