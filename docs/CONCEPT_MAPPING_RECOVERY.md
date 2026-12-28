# Concept Mapping Recovery Report (Phase 5E.2)

**Adapter version:** `intelligence/orbit10k.py` bumped to **`orbit10k-map-2`**  
**Total source identifiers:** `580`  
**Canonical Orbit syllabus:** `nmc-2026-map2` (`265` learning objectives)

## Classification Shift (`map-1` → `map-2`)

| Classification | `map-1` (5E.1) | `map-2` (5E.2) | Delta |
|---|---:|---:|---:|
| High-confidence candidate | `471` | **`476`** | **`+5`** |
| Medium-confidence candidate | `97` | **`94`** | **`-3`** |
| Unmapped | `10` | **`8`** | **`-2`** |
| Ambiguous | `2` | **`2`** | `0` |
| **Total** | **`580`** | **`580`** | `0` |

## Recovered Mappings (`+5` High-Confidence = `+250` Eligible Qs)

- **Physics (`+50` Qs):** `n18` (`ω = √(k/m)`, SHM spring) → `p10-1` (upgraded from `Unmapped`).
- **Chemistry (`+200` Qs):**
  - `n40` (`ΔTf = Kf·m`, freezing-point depression) → `c5-4` (upgraded from `Unmapped`).
  - `n36` (`ΔG = ΔH − TΔS`), `n41` (mole fraction), `n49` (`rate = k[A]²[B]`) promoted from `NUMERIC_MEDIUM` to `High-confidence`.

## Intentionally Preserved Honest Non-Upgrades

- **Wrong-concept trap avoided:** `orb10-n03` (free fall `v = √(2gh)`) was NOT mapped to `p2-4`, because live DB verification showed `p2-4` is *"Determine acceleration in uniform circular motion"*.
- **Strict same-unit rule enforced:** `orb10-c18.5/6/7` (`CH3CN`, `CH3NO2`, `CH3CONH2` in unit `c18`) were NOT forced onto `c14-2`; reverted from `orbit10k_aliases.py` and kept honestly `Unmapped`.
- **Remaining `Medium` (`94`) / `Unmapped` (`8`) / `Ambiguous` (`2`):** Include `n04` (`F=ma`), `n11` (`I=MR²`), `n14` (`Q=mcΔT`), `n19` (`F=qE`), `n24` (`F=BIL`), `n34` (`He+H` electrons), `n42` (`Kc`), `n44` (`Q=It`), `n46` (`Ag deposited`). Zero forced mappings.

## Objective Coverage of High Mappings

- Objectives with at least one High-confidence 10K mapping: **`164 / 265`**
- Objectives with eligible imported 10K `Guided` candidates: **`116 / 265`** (`74` Physics, `42` Chemistry, `0` Biology)
