# Orbit NEET 2027 — Visual Acceptance Report

**Date:** 29 December 2026  
**Harness:** `.audit/phase7-ui/ui_qa.py` + `.audit/phase7-ui/qa_settings.py` (disposable SQLite fixture DB `ui_qa.sqlite3` on port `8001` — personal `db.sqlite3` never modified).  
**Browser Engine:** Playwright Chromium (`channel="chrome"` headless).  
**WebKit / Real Safari Note:** Playwright WebKit binary is **not installed** in this environment (`~/Library/Caches/ms-playwright` absent). Automated screenshots therefore verify **Chromium** rendering, **not** native Safari. Manual owner refresh in Safari (`Cmd+Shift+R`) is recommended to confirm cache invalidation and native WebKit rendering.

## Automated Checks Summary
- **Routes checked:** 15 authenticated routes + Login (Dark & Light)
- **Console errors:** `0`
- **Failed network requests (`>= 400`):** `0`
- **Horizontal overflow (`scrollWidth > innerWidth + 1`):** `0` across all tested viewports (`360×800`, `390×844`, `768×1024`, `1024×768`, `1440×900`, `1920×1080`).

## Visually Inspected Screenshot Evidence
Screenshots saved under `.audit/phase7-ui/before/` and `.audit/phase7-ui/after/`:
- `overview_dark_1440x900.png` (before & after)
- `overview_light_1440x900.png` (after)
- `overview_dark_390x844.png`, `overview_dark_768x1024.png`, `overview_dark_1920x1080.png` (after)
- `brain_dark_1440x900.png` (before & after), `brain_light_1440x900.png`, `brain_dark_390x844.png`
- `mentor_dark_1440x900.png` (before & after)
- `map_dark_1440x900.png` (before & after)
- `planner_dark_1440x900.png` (before & after)
- `historical_dark_1440x900.png` (before & after)
- `diagnostics_dark_1440x900.png`, `review_dark_1440x900.png`, `qi_dark_1440x900.png`, `practice_dark_1440x900.png`, `settings_dark_1440x900.png`, `login_dark_1440x900.png`

## Key Visual Defects Caught & Fixed During QA
1. **Unreadable Historical `no_data` banner (`historical_dark_1440x900.png`):** Fixed hardcoded `#fffbeb` background + light text → dual-theme `.alert-warn` tokens.
2. **Focus double-border on form inputs (`login_dark_1440x900.png`):** Replaced `outline` + `border-color` conflict with clean single accent border + subtle focus halo.
3. **Mobile topbar truncation (`overview_dark_390x844.png`):** Hid `.topbar-title` on `< 960px` so mobile header remains spacious (`[Menu] [Orbit] · [Theme] [Log out]`).
4. **Syllabus map filter wrapping (`map_dark_1440x900.png`):** Upgraded `.filters` to a balanced 4-column desktop grid with `Syllabus` spanning 2 columns and right-aligned `Apply / Clear`.
5. **Mentor raw mode slug (`mentor_dark_1440x900.png`):** Replaced `|cut:"_"` (`learnbasics`) with clean `{{ s.mode }}`.
6. **Note on stitched mobile screenshots:** In `full_page=True` headless capture, `position: fixed` `.bottom-nav` draws at the viewport fold inside the stitched image; during normal mobile scrolling it pins cleanly to the bottom edge.

## Formal Accessibility Disclaimer
Contrast tokens, keyboard skip-links, focus indicators, semantic landmarks, `aria-current="page"`, and reduced-motion rules are implemented, but no independent third-party **WCAG 2.2 AA** certification has been performed.
