# Question Diversity & Family Expansion Report (Phase 5E.2)

## Current Live Question Bank Inventory (Personal `db.sqlite3`)

| Category | Count | State | Purpose | Academic Approval |
|---|---:|---|---|---|
| Legacy Demo seed | `24` | `Demo` | Demo only | Unverified Demo |
| Authored Phase 5D/5E originals | `513` | `Pending` | Various | `0` Approved |
| Phase 5E.1 gap replacement originals | `56` | `Pending` | `Guided` | `0` Approved |
| **Phase 5E.2 diverse originals** | **`36`** | **`Pending`** | **`Guided`** | **`0` Approved** |
| Preserved `p5e-gap-*` stubs | `56` | `Pending` | Placeholder | `0` Approved |
| **Orbit 10K `map-2` subset** | **`2,975`** | **`Pending`** | **`Guided`** | **`0` Approved** |
| **Total DB questions** | **`3,660`** | `24` Demo / `3,636` Pending | — | **`0` Approved** |

**Distinct `Pending` families in DB:** **`722`** (up from `506` authored / `562` incl. stubs in Phase 5E).

## New Phase 5E.2 Diverse Original Pack (`phase5e2-diverse-36.json`)

- **36 brand-new, non-cosmetic families** (`12` Physics, `12` Chemistry, `12` Biology), source `orbit-5e2-original-drafts` (`verified=False`, **NOT PYQs**), imported idempotently as `Pending` / `Guided`.
- Format mix deliberately broadens beyond formula substitution:
  - **Assertion-Reason** (`9` Qs)
  - **Statement I & Statement II** (`9` Qs)
  - **Match the Following** (`6` Qs)
  - **Graph / Trend Interpretation** (`4` Qs)
  - **Process / Historical / Stability Sequencing** (`4` Qs)
  - **Conceptual Trap & Dimensional Analysis** (`4` Qs)

## Template-Similarity Honesty Note

- In the `10,000`-item Orbit 10K archive, `115` source families generate `10,000` practice items (`similarity_clusters=7,020`, `cluster_variants=2,980`, `near_shape_variants=2,483`).
- Orbit **never** treats cosmetic numeric substitutions as independent question families or genuine PYQs.
- Every imported Orbit 10K item carries `purpose='Guided'`, `difficulty='Unknown'`, `state='Pending'`, and is excluded from independent mastery assessment selection.
