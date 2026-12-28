# Independent numeric checks

All 50 known templates are implemented in `intelligence/numerical_10k.py`. The fixed exact stem forms bind variables, units, constants and conditions. The verifier extracts only two bounded positive integer inputs, uses explicitly coded arithmetic and math functions, rejects other prompt formats and checks all four numeric choices. No supplied substitution expression is executed. Formulas cover motion, mechanics, thermodynamics, waves, electricity, optics, atomic/mole calculations, solutions, pH, electrochemistry, kinetics and combustion. Tests verify a wrong key and an altered/unsupported stem.

|Result|Count|
|---|---:|
|Numerical records processed|2,500|
|Independently calculated closest answer matched|2,500|
|Incorrect numerical answer detected|0|
|Ambiguous closest rounding|0|
|Unsupported template / invalid assumptions detected|0|

The closest option must be unique and within a relative tolerance of 0.0001 or an absolute tolerance of 1e-7. Equivalent numeric options and nonfinite results are refused. The original archive is unchanged. The calculation pass verifies arithmetic under frozen prompt assumptions; it does not establish scientific wording, all dimensional/physical/significant-figure concerns, difficulty calibration or specialist approval. Subject-specific existing screening still flags manual-review requirements. Per-record result and expected value are private. No independent approved assessment content was generated.
