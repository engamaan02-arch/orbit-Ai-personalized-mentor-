"""Independent arithmetic checks for the frozen 50 original draft templates.

The exact prompt patterns bind input units, conditions and constants. Do not
evaluate archive expressions. The formulas below are independent implementations.
No result establishes specialist approval.
"""

import math
import re

PROMPTS = {
    "orb10-n01": "A cyclist maintains {a} m/s for {b} s. Distance in metres?",
    "orb10-n02": "Starting at {a} m/s a car accelerates forward at {b} m/s² for 4 s. Final speed in m/s?",
    "orb10-n03": "A stone is dropped from {a} m above a platform that is {b} m above ground. Impact speed at ground in m/s ignoring drag, g = 10 m/s²?",
    "orb10-n04": "A net force of {a} N acts on {b} kg. Acceleration in m/s²?",
    "orb10-n05": "A {a} kg cart moves at {b} m/s. Momentum magnitude in kg m/s?",
    "orb10-n06": "A sliding block experiences a normal force of {a} N. For kinetic friction coefficient {b}/100, find friction in N.",
    "orb10-n07": "A {a} N force acts at 60° to a displacement of {b} m. Work in J?",
    "orb10-n08": "A {a} kg body moves at {b} m/s. Translational kinetic energy in J?",
    "orb10-n09": "A machine lifts {a} kg vertically by {b} m in 5 s at constant speed. Useful power in W for g = 10 m/s²?",
    "orb10-n10": "A perpendicular force of {a} N acts at radius {b} cm. Torque magnitude in N m?",
    "orb10-n11": "A thin ring of mass {a} kg has radius {b} cm. Inertia about the central normal axis in kg cm²?",
    "orb10-n12": "Surface gravity is {a} m/s² on a spherical planet of radius R. Gravity at distance {b}R from centre in m/s²?",
    "orb10-n13": "A liquid of density {a} × 100 kg/m³ is {b} m deep. Gauge pressure at bottom in kPa for g = 10 m/s²?",
    "orb10-n14": "Heat {a} g of water by {b} K with no loss. Energy in J if c = 4.2 J/(g K)?",
    "orb10-n15": "A gas absorbs {a} J and has {b} J of work done on it. Internal energy rise in J?",
    "orb10-n16": "An ideal gas has nRT = {a} J and occupies {b} litres. Pressure in kPa?",
    "orb10-n17": "A wave has wavelength {a} cm and frequency {b} Hz. Speed in cm/s?",
    "orb10-n18": "A mass {a} kg oscillates on an ideal spring of stiffness {b} N/m. Angular frequency in rad/s?",
    "orb10-n19": "A positive {a} μC charge is in a uniform field of {b} N/C. Force in μN?",
    "orb10-n20": "A {a} μF capacitor has {b} V across it. Energy in μJ?",
    "orb10-n21": "Resistors of {a} Ω and {b} Ω in series across 24 V. Current in A?",
    "orb10-n22": "Two resistors of {a} Ω and {b} Ω are in parallel. Equivalent resistance in Ω?",
    "orb10-n23": "A {a} Ω resistor carries {b} A for 3 s. Heat in J?",
    "orb10-n24": "A wire of length {a} cm carries {b} A perpendicular to a uniform field of 0.5 T. Force in N?",
    "orb10-n25": "Flux per turn drops uniformly by {a} mWb in {b} ms in a 20 turn coil. Emf magnitude in V?",
    "orb10-n26": "An ideal transformer has {a} primary turns and {b} secondary turns. Output RMS voltage in V for 12 V RMS input?",
    "orb10-n27": "Thin converging lenses of powers {a} D and {b} D are in contact in air. Effective focal length in cm?",
    "orb10-n28": "In a small-angle double slit experiment λ = 500 nm, screen distance {a} m and separation {b} mm. Fringe width in mm?",
    "orb10-n29": "A photon has energy {a} eV above a surface threshold of {b} eV. Find incident photon energy in eV.",
    "orb10-n30": "A nucleus contains {a} protons and {b} neutrons. Mass number?",
    "orb10-n31": "A sample of mass {a} g has molar mass {b} g/mol. Amount in mol?",
    "orb10-n32": "A mixture has {a} g salt and {b} g water. Salt mass percent?",
    "orb10-n33": "A synthesis produces {a} g product and falls {b} g short of theoretical yield. Percentage yield?",
    "orb10-n34": "A neutral cluster of {a} helium atoms and {b} hydrogen atoms contains how many electrons?",
    "orb10-n35": "Breaking bonds absorbs {a} kJ and forming bonds releases {b} kJ. Net enthalpy change in kJ for these steps?",
    "orb10-n36": "At 300 K a reaction has ΔH = −{a} kJ/mol and ΔS = +{b} J/(mol K). Find ΔG in kJ/mol.",
    "orb10-n37": "Dissolve {a} mmol solute to make {b} mL solution. Molarity in mol/L?",
    "orb10-n38": "A solution contains {a} mmol solute per {b} g solvent. Molality in mol/kg?",
    "orb10-n39": "Dilute {a} mL of 2 M solution with {b} mL water. Final molarity assuming additive volumes?",
    "orb10-n40": "A dilute ideal non-electrolyte solution has molality {a}/100 mol/kg and Kf = {b} K kg/mol. Freezing point depression in K?",
    "orb10-n41": "Mix {a} mol of A with {b} mol of B without reaction. Mole fraction of B?",
    "orb10-n42": "At equilibrium for A ⇌ B the concentrations are {a} and {b} mmol/L respectively. Find Kc.",
    "orb10-n43": "A dilute solution has hydrogen ion concentration ({a}/{b}) × 10⁻³ M. Estimate pH assuming ideal behaviour.",
    "orb10-n44": "Electrolysis uses a steady {a} A for {b} minutes. Charge in C?",
    "orb10-n45": "Cathode and anode standard reduction potentials are +{a} mV and −{b} mV respectively. Standard cell potential in mV?",
    "orb10-n46": "With perfect efficiency {a} A flows for {b} s through Ag⁺ solution. Amount of Ag deposited in μmol for F = 96500 C/mol?",
    "orb10-n47": "Reactant concentration drops by {a} mmol/L in {b} s. Mean disappearance rate in mmol/(L s)?",
    "orb10-n48": "First order half-life is {a} min. Time in minutes for the amount to fall to 1/2^{b} of initial value?",
    "orb10-n49": "For rate = k[A]²[B], multiply [A] by {a} and [B] by {b}. Rate multiplier at fixed temperature?",
    "orb10-n50": "A mixture contains {a} mol methane and {b} mol ethane. Moles of oxygen for complete combustion?",
}

# a and b are the independently extracted values in the units named in PROMPTS.
FORMULAS = (
    lambda a, b: a * b,
    lambda a, b: a + 4 * b,
    lambda a, b: math.sqrt(20 * (a + b)),
    lambda a, b: a / b,
    lambda a, b: a * b,
    lambda a, b: a * b / 100,
    lambda a, b: a * b / 2,
    lambda a, b: a * b * b / 2,
    lambda a, b: 2 * a * b,
    lambda a, b: a * b / 100,
    lambda a, b: a * b * b,
    lambda a, b: a / b**2,
    lambda a, b: a * b,
    lambda a, b: 4.2 * a * b,
    lambda a, b: a + b,
    lambda a, b: a / b,
    lambda a, b: a * b,
    lambda a, b: math.sqrt(b / a),
    lambda a, b: a * b,
    lambda a, b: a * b * b / 2,
    lambda a, b: 24 / (a + b),
    lambda a, b: a * b / (a + b),
    lambda a, b: 3 * a * b * b,
    lambda a, b: a * b / 200,
    lambda a, b: 20 * a / b,
    lambda a, b: 12 * b / a,
    lambda a, b: 100 / (a + b),
    lambda a, b: 0.5 * a / b,
    lambda a, b: a + b,
    lambda a, b: a + b,
    lambda a, b: a / b,
    lambda a, b: 100 * a / (a + b),
    lambda a, b: 100 * a / (a + b),
    lambda a, b: 2 * a + b,
    lambda a, b: a - b,
    lambda a, b: -a - 0.3 * b,
    lambda a, b: a / b,
    lambda a, b: a / b,
    lambda a, b: 2 * a / (a + b),
    lambda a, b: a * b / 100,
    lambda a, b: b / (a + b),
    lambda a, b: b / a,
    lambda a, b: 3 - math.log10(a / b),
    lambda a, b: 60 * a * b,
    lambda a, b: a + b,
    lambda a, b: a * b * 1e6 / 96500,
    lambda a, b: a / b,
    lambda a, b: a * b,
    lambda a, b: a * a * b,
    lambda a, b: 2 * a + 3.5 * b,
)
PATTERNS = {
    key: re.compile(
        re.escape(prompt)
        .replace(r"\{a\}", r"(?P<a>[0-9]+)")
        .replace(r"\{b\}", r"(?P<b>[0-9]+)")
        + re.escape(" Select the closest value.")
    )
    for key, prompt in PROMPTS.items()
}


def verify(row):
    family = row.get("family_candidate")
    pattern = PATTERNS.get(family)
    match = pattern.fullmatch(row.get("question", "")) if pattern else None
    if not match:
        return {"status": "unsupported_template"}
    try:
        a, b = int(match["a"]), int(match["b"])
        if not 0 < a <= 100000 or not 0 < b <= 100000:
            return {"status": "invalid_assumptions"}
        expected = FORMULAS[int(family[-2:]) - 1](a, b)
        options = [float(x) for x in row["options"]]
        if not all(math.isfinite(x) for x in options) or len(set(options)) != 4:
            return {"status": "invalid_options"}
        distances = [abs(x - expected) for x in options]
        closest = min(distances)
        choices = [
            i
            for i, d in enumerate(distances)
            if math.isclose(d, closest, abs_tol=1e-10, rel_tol=1e-9)
        ]
        if len(choices) != 1:
            return {"status": "ambiguous_rounding", "expected": expected}
        correct = choices[0]
        if not math.isclose(options[correct], expected, rel_tol=0.0001, abs_tol=1e-7):
            return {"status": "ambiguous_rounding", "expected": expected}
        return {
            "status": "independently_verified"
            if correct == row["correct_index_zero_based"]
            else "incorrect_answer",
            "expected": expected,
            "correct_index": correct,
        }
    except (ValueError, TypeError, KeyError, ArithmeticError):
        return {"status": "invalid_assumptions"}
