# Formula & Misconception Coverage Report (Phase 5E.2)

## Versioned JSON Packs (Protected Local Staging)

- **Formulas pack:** `.audit/content-staging/json-packs/formulas-phase5e2.json` (`0600`)
  - Pre-5E.2 base (`formulas-complete.json`): `90`
  - **Added in Phase 5E.2:** **`+30`** (`16` Physics, `8` Chemistry, `6` quantitative Biology)
  - **Total formulas:** **`120`** (`81` Physics, `31` Chemistry, `8` Biology)
  - Every record includes: `id`, `concept_id` (verified against `study_concept`), `subject`, `name`, `expression`, `variables`, `units`, `conditions_of_validity`, and `review_state="pending_review"`.
- **Misconceptions pack:** `.audit/content-staging/json-packs/misconceptions-phase5e2.json` (`0600`)
  - Pre-5E.2 base (`misconceptions-complete.json`): `65`
  - **Added in Phase 5E.2:** **`+27`** (`9` Physics, `9` Chemistry, `9` Biology)
  - **Total misconceptions:** **`92`** (`37` Physics, `28` Chemistry, `27` Biology)
  - New records explicitly tagged `evidence_basis="pedagogical_plausible_not_empirical"` (NOT claimed as empirically observed student behaviour) and `review_state="pending_review"`.

## Key Phase 5E.2 Additions

- **Physics (`+16` formulas, `+9` misconceptions):** YDSE fringe width (`β=λD/d`), Brewster's law, thin prism deviation, de Broglie wavelength, Bohr H-atom energy levels, force between parallel wires, galvanometer shunt, capacitors in series, dielectric energy (`battery vs isolated`), ideal transformer, beat frequency, closed organ pipe harmonics, capillary rise, linear thermal expansion, latent heat, mean free path.
- **Chemistry (`+8` formulas, `+9` misconceptions):** Mayer's relation (`Cp−Cv=R`), van 't Hoff factor (`i=1+α(n−1)`), `ΔG°=−nFE°`, `Ksp=s²`, spin-only magnetic moment (`μ=√(n(n+2))`), empirical/molecular ratio, `ΔG=ΔG°+RTlnQ`, Arrhenius equation.
- **Biology (`+6` formulas, `+9` misconceptions):** Hardy-Weinberg (`p²+2pq+q²=1`), recombination frequency / map distance, Verhulst-Pearl logistic growth (`dN/dt=rN(K−N)/K`), exponential plant growth (`W₁=W₀e^(rt)`), vital capacity (`VC=TV+IRV+ERV`), cardiac output (`CO=SV×HR`).

## Academic Status

- All `120` formulas and `92` misconceptions remain **`pending_review`** until independent specialist sign-off.
- Zero existing JSON packs were overwritten (`formulas-complete.json` and `misconceptions-complete.json` preserved).
