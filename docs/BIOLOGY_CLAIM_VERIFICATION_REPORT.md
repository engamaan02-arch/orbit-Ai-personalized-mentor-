# Biology 250-Claim Verification Report

**Date:** 29 December 2026  
**Source ledger:** `.audit/master-expansion/biology_claims_ledger.json`  
**Total claims investigated:** **`250 / 250`** across `25` families (`orb10-b01` .. `orb10-b25`)  
**Human specialist approval:** **`0 / 250`** (all claims remain pending independent sign-off)

## Summary of Outcomes

| Outcome | Count | Notes |
|---|---:|---|
| `supported` | **`216`** | Supported by authoritative references (NCBI Bookshelf / StatPearls, LibreTexts, CDC, Britannica, academic curricula) |
| `supported_with_qualification` | **`33`** | Accurate with explicit scope/terminology caveats (`24` from `bio1` + `9` added during full audit) |
| `outdated` | **`1`** | **`orb10-b01-c09`** (*Gonyaulax* → *Lingulodinium polyedra* taxonomic revision) |
| `contradicted` | `0` | — |
| `ambiguous` / `insufficient_evidence` | `0` | — |

## Key Qualifications & Revision Recorded

- **`orb10-b01.9` (`outdated` — QUARANTINED):** Formerly *Gonyaulax polyedra*, reclassified as *Lingulodinium polyedra*. All **`60`** linked Orbit 10K Biology archive rows remain strictly quarantined.
- **`orb10-b04.10` (`supported_with_qualification`):** Epipetalous = stamens fused to petals (distinct from epiphyllous = fused to perianth/tepals).
- **`orb10-b07.5` (`supported_with_qualification`):** Sucrose = α-D-glucose + β-D-fructose linked α(1→2)β (non-reducing).
- **`orb10-b12.1` (`supported_with_qualification`):** Tidal volume ~400–500 mL typical healthy adult quiet breath.
- **`orb10-b13.10` (`supported_with_qualification`):** Hypothalamus coordinates ANS/endocrine homeostasis broadly (thirst, temperature, hunger, circadian, pituitary).
- **`orb10-b17.10` (`supported_with_qualification`):** Sickle-cell substitution is `p.Glu6Val` in mature β-globin (*HBB*, chromosome 11).
- **`orb10-b20.3` (`supported_with_qualification`):** Formal taxonomy: *Salmonella enterica* subsp. *enterica* serovar Typhi.
- **`orb10-b23.1` (`supported_with_qualification`):** Bt Cry protoxins (`cry1Ac`/`cry2Ab`) activate specifically in alkaline lepidopteran midgut.
- **`orb10-b23.4` (`supported_with_qualification`):** Mature insulin consists of A and B chains linked by disulfide bonds; C-peptide removed.
- **`orb10-b25.6` (`supported_with_qualification`):** Humification yields dark, amorphous, decay-resistant colloidal organic humus.

## Individual Re-Screening of All 5,000 Biology Archive Rows

- **Examined:** `5,000`
- **Passed all 6 strict gates (`eligible_pending`, imported with honest original `25` family IDs):** **`4,882`**
  - `mismatch`: `1,722` · `match`: `1,596` · `ordered_pair`: `1,096` · `recall`: `468`
- **Retained in quarantine:** **`118`**
  - `claim_outdated_or_revision_required` / `unsupported_claim` (`orb10-b01.9`): `60`
  - `missing_canonical_mapping`: `58`

No synthetic or invented NBK IDs, URLs, or page numbers were fabricated. External AI ingestion of CC BY-NC-SA sources remains disabled.
