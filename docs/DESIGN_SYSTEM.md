# Orbit NEET 2027 — Centralized Design System

**Stylesheet:** `study/static/study.css`  
**Scoped Companions:** `study/static/bank.css`, `study/static/map.css`, `intelligence/static/mentor.css`, `intelligence/static/qi.css`  
**External dependencies:** None (system UI font stack, inline SVGs, local KaTeX).

## Color Tokens

### Dark Theme (Default — Midnight)
| Token | Value | Role |
|---|---|---|
| `--bg` | `#0B101B` | Page canvas |
| `--sidebar` | `#101622` | Persistent sidebar surface |
| `--surface` | `#151E2D` | Primary card / table surface |
| `--surface-2` | `#1B2738` | Elevated / hover / pill background |
| `--surface-3` | `#223047` | Secondary hover |
| `--ink` | `#F1F5F9` | Primary text |
| `--muted` | `#94A3B8` | Secondary copy & labels |
| `--subtle` | `#64748B` | Micro-labels & footer |
| `--line` | `#263449` | Hairline borders |
| `--line-strong` | `#364966` | Form input / secondary button borders |
| `--accent` | `#2DD4BF` | Primary interactive accent |
| `--accent-ink` | `#042F2E` | Primary button foreground |
| `--physics` | `#60A5FA` | Physics subject accent (blue) |
| `--chemistry` | `#A78BFA` | Chemistry subject accent (violet) |
| `--biology` | `#34D399` | Biology subject accent (green) |

### Light Theme
| Token | Value | Role |
|---|---|---|
| `--bg` | `#F5F7FB` | Page canvas |
| `--sidebar` | `#FFFFFF` | Persistent sidebar |
| `--surface` | `#FFFFFF` | Primary card surface |
| `--surface-2` | `#F1F5F9` | Elevated / subtle fills |
| `--ink` | `#0F172A` | Primary text |
| `--muted` | `#475569` | Secondary copy |
| `--line` | `#E2E8F0` | Hairline borders |
| `--accent` | `#0F766E` | Primary teal accent |
| `--physics` | `#1D4ED8` | Physics blue |
| `--chemistry` | `#6D28D9` | Chemistry violet |
| `--biology` | `#047857` | Biology green |

## Semantic Alerts (Dual-Theme Safe)
- `--warn-soft` / `--warn-border` / `--warn-ink` (fixes dark-mode readability of warning banners such as Historical `no_data` and Independent workspace notices).
- `--err-soft` / `--err-border` / `--err-ink`.
- `--info-soft` / `--info-border`.
- `--ok-soft` / `--ok-border`.

## Layout & Spacing
- **Desktop breakpoint:** `>= 960px` (`--sidebar-w: 256px`, `--topbar-h: 60px`, `--content-max: 1120px`).
- **Mobile (`< 960px`):** Sticky header, slide-over drawer with backdrop, 5-item bottom nav with `env(safe-area-inset-bottom)` clearance and bottom content padding (`calc(86px + env(safe-area-inset-bottom))`).
- **Radii:** `--radius-sm: 8px`, `--radius: 12px`, `--radius-lg: 16px`, pills `999px`.
- **Typography:** System stack (`-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, system-ui`), tabular numerals for KPI counters and schedules.

## Reusable Components
- `.page-head` + `.page-head-actions`
- `.tabs` (underline tab bar for AI Tutor, Planner, Revision)
- `.hero-card` / `.focus`
- `.stats` / `.stat-grid` / `.stat-tile`
- `.row` (hairline-divided list rows)
- `.subject-tag[data-subject]` (automatic Physics/Chemistry/Biology color coding)
- `.pill` / `.pill-accent` / `.pill-warn`
- `.ws-badge` (topbar workspace indicator dot)
- `.toolbar` & `.table-card` / `.table-wrap`
- `.alert-warn` / `.alert-err` / `.notice` / `.status-msg`
- `.empty-state`
- `.switch` (workspace selector, no longer polluted by `bank.css`)
