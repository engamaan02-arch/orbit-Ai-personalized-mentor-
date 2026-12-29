# Orbit NEET 2027 — Phase 48.4 Actual Academic Production Report

**Date:** 29 December 2026  
**Backup:** `backups/pre-484-*/db.sqlite3` (mode `0600`)  
**Rehearsal:** `.audit/phase484/rehearsal.sqlite3` (double-pass idempotent: `+211 / +30` pass 1, `+0 / +0` pass 2)  
**Personal `db.sqlite3` post-import SHA-256:** `b779c937a83ef8d3b6b1fd2a8a95d5b8e8973fa9a356c4804c879a9f3875922a` (mode `0600`, `integrity_check: ok`, `fk_check: []`)  
**Source code/provenance:** `orbit-phase484-original` (`AI candidate`, `verified=0`, **NOT PYQ**, **Pending specialist review**).

## Before vs After Verified Numbers

| Metric | Before (Phase 48) | After (Phase 48.4) | Delta |
|---|---:|---:|---:|
| Total DB question rows | `11,247` | **`11,458`** | `+211` |
| Substantive non-stub `Pending` | `11,167` | **`11,378`** | `+211` |
| Distinct non-stub families | `2,092` | **`2,303`** | **`+211`** |
| Physics Qs / families | `2,647` / `478` | **`2,731` / `562`** | **`+84`** |
| Chemistry Qs / families | `2,650` / `606` | **`2,747` / `703`** | **`+97`** |
| Biology Qs / families | `5,870` / `1,008` | **`5,900` / `1,038`** | **`+30`** |
| Canonical chapters `>= 20` families | `26 / 50` | **`50 / 50`** | **`+24` (0 below target!)** |
| Thin explanations (`< 20` chars) | `30` | **`0`** | **`-30` (100% repaired!)** |
| Total flagged warnings | `691` | **`671`** | `-20` |
| `L1` Foundation | `4,372` | `4,372` | `0` (preserved) |
| `L2` Standard NEET-style | `5,766` | **`5,804`** | `+38` |
| `L3` Challenging | `975` | **`1,129`** | **`+154`** |
| `L4` Advanced multi-concept | `54` | **`73`** | **`+19`** |
| `Diagnostic` Pending / unflagged families | `68` / `66` | **`134` / `126`** | **`+66`** |
| `Retest` Pending / unflagged | `56` / `48` | **`106` / `94`** | **`+50`** |
| `Retention` Pending / unflagged | `59` / `50` | **`100` / `91`** | **`+41`** |
| Non-archive Mock reserve (unflagged) | `362` | **`479`** | **`+117`** |
| Specialist `Approved` questions | `0` | **`0`** | `0` (gate intact!) |
| Demo / Preserved stubs | `24` / `56` | `24` / `56` | preserved |

## Honest Remaining Production Gaps (Do NOT Inflate!)
- **`L3` Challenging target (`3,000`):** Current **`1,129`** → remaining gap **`1,871`** genuine challenging families.
- **`L4` Advanced target (`667`):** Current **`73`** → remaining gap **`594`** multi-concept families.
- **Purpose pool targets:** `Diagnostic` `134/1,000`, `Retest` `106/750`, `Retention` `100/750`, `Mock reserve` `479/1,000`.
- **Remaining heuristic flags (`671`):** `bio_low_domain_signal: 396`, `chem_low_domain_signal: 272`, `phy_missing_units: 2` (verified valid: vector units & dimensionless ratio), `stem_too_short: 1` (verified valid: *"What is biopiracy?"*).
- **Zero fake approvals:** All `11,378` substantive Pending items await independent specialist review; `0` historical PYQ papers acquired.
