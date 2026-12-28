"""Offline query understanding, Hinglish/Hindi normalization, and intent routing.

Never modifies historical vector identities in providers.terms(). Preserves the
original query verbatim and handles scientific formulas/notation safely.
"""

import re
import unicodedata
from dataclasses import dataclass

# High-precision Hinglish / Hindi / NEET abbreviation -> canonical English search tokens.
QUERY_ALIASES = {
    # Physics (Hindi/Hinglish/abbrev)
    "vidyut": "electric",
    "vidyutdhara": "current",
    "dhara": "current",
    "bijli": "electric",
    "pratirodh": "resistance",
    "vibhav": "potential",
    "vibhavantar": "voltage",
    "gati": "motion",
    "veg": "velocity",
    "chaal": "speed",
    "tvaran": "acceleration",
    "bal": "force",
    "karya": "work function",
    "urja": "energy",
    "shakti": "power",
    "sanveg": "momentum",
    "ghurnan": "rotation",
    "gurutvakarshan": "gravity",
    "ushma": "heat",
    "taap": "temperature",
    "tarang": "wave",
    "darpana": "mirror",
    "darpan": "mirror",
    "apvartan": "refraction",
    "paravartan": "reflection",
    "chumbak": "magnetic",
    "prakash": "light",
    "aavesh": "charge",
    "dharita": "capacitance",
    "preran": "induction",
    "shm": "shm harmonic",
    "tir": "total internal reflection",
    "ydse": "ydse interference fringe",
    "lcr": "lcr resonance impedance",
    "emf": "emf voltage",
    "ke_kin": "kinetic energy",
    "pe": "potential energy",
    "rms": "rms",
    # Chemistry (Hindi/Hinglish/abbrev)
    "mol": "mole",
    "molar": "molar",
    "saandrata": "concentration",
    "vilayan": "solution",
    "samya": "equilibrium",
    "samyavastha": "equilibrium",
    "aml": "acid",
    "kshar": "base",
    "ushmagatiki": "thermodynamics",
    "abhikriya": "reaction",
    "utprerak": "catalyst",
    "bandh": "bond",
    "sanrachna": "structure",
    "avaran": "periodic",
    "sankaran": "hybridization",
    "upchayan": "oxidation",
    "apchayan": "reduction",
    "ph": "ph",
    "pka": "pka",
    "ksp": "ksp solubility product",
    "iupac": "iupac nomenclature",
    "raoult": "raoult ideal nonideal",
    "arrhenius": "arrhenius activation energy",
    "nernst": "nernst cell potential",
    "kjeldahl": "kjeldahl nitrogen",
    "sandmeyer": "sandmeyer diazonium",
    "sn1": "sn1 substitution",
    "sn2": "sn2 substitution",
    "bf3": "bf3 trigonal planar",
    "co2": "co2 linear dipole",
    "nh3": "nh3 pyramidal",
    "kmno4": "kmno4 permanganate",
    "k2cr2o7": "k2cr2o7 dichromate",
    "h2o": "water",
    "nacl": "nacl",
    "cfc": "cfc ozone",
    "ddt": "ddt",
    # Biology (Hindi/Hinglish/abbrev)
    "koshika": "cell",
    "kosha": "cell",
    "kendra": "nucleus",
    "kendrak": "nucleus",
    "vibhajan": "division",
    "mitochondria": "mitochondrion mitochondria",
    "powerhouse": "mitochondrion atp",
    "prakashsanshleshan": "photosynthesis",
    "shwasan": "respiration",
    "paachan": "digestion",
    "rakta": "blood",
    "rakt": "blood",
    "hriday": "heart cardiac",
    "vrikka": "nephron kidney",
    "tantrika": "nerve neuron",
    "prajanan": "reproduction",
    "anuvanshik": "genetics inheritance",
    "utparivartan": "mutation",
    "vikas": "evolution",
    "pratirodhak": "immunity",
    "tika": "vaccination vaccine",
    "paristhitiki": "ecology ecosystem",
    "jaiv": "bio biodiversity",
    "atp": "atp",
    "dna": "dna",
    "rna": "rna",
    "mrna": "mrna genetic code",
    "adh": "adh vasopressin",
    "fsh": "fsh",
    "lh": "lh ovulation",
    "rq": "rq respiratory quotient",
    "vc": "vital capacity",
    "tlc": "total lung capacity",
    "npp": "npp gpp productivity",
    "gpp": "gpp npp productivity",
    "hw": "hardy weinberg",
    "zift": "zift art",
    "gift": "gift art",
    "iut": "iut art",
    "iud": "iud contraceptive",
    "bt": "bt cotton cry",
    "rnai": "rnai",
    "geac": "geac biosafety",
    "bod": "bod",
    "rubisco": "rubisco calvin c4",
    "pep": "pep c4",
    "sa": "sa node pacemaker",
    "hb": "haemoglobin oxygen",
    "ab": "ab blood group codominance",
    "abo": "abo blood group",
    # Common Hinglish connectors (filtered as stop words after aliasing)
    "relation": "relation",
    "antar": "difference",
    "fark": "difference",
    "udaharana": "example",
    "udaharan": "example",
    "paribhasha": "definition",
    "sutra": "formula",
    "niyam": "law",
    "kaam": "function",
    "galti": "mistake misconception",
    "aasan": "easy simple",
    "samjhao": "explain",
    "batao": "explain",
    "kaise": "how",
    "kyon": "why",
    "kyu": "why",
    "kya": "what",
    "aur": "and",
    "mein": "in",
    "par": "on",
    "se": "from",
    "ke": "of",
    "ki": "of",
    "ka": "of",
    "ko": "to",
    "hai": "is",
    "hota": "is",
    "hoti": "is",
    "hote": "are",
    "mujhe": "me",
    "mera": "my",
    "meri": "my",
    "mere": "my",
}

QUERY_STOP = frozenset(
    {
        "a",
        "an",
        "the",
        "of",
        "in",
        "to",
        "at",
        "and",
        "or",
        "for",
        "by",
        "on",
        "with",
        "from",
        "as",
        "what",
        "how",
        "why",
        "when",
        "where",
        "which",
        "who",
        "are",
        "is",
        "was",
        "were",
        "be",
        "been",
        "do",
        "does",
        "did",
        "can",
        "could",
        "should",
        "would",
        "will",
        "tell",
        "me",
        "my",
        "about",
        "explain",
        "easy",
        "simple",
        "please",
        "define",
        "definition",
        "show",
        "give",
        "find",
        "between",
        "difference",
        "relation",
        "example",
        "function",
        "concept",
        "formula",
        "equation",
        "numerical",
        "numericals",
        "mistake",
        "mistakes",
        "common",
        "kya",
        "hai",
        "ka",
        "ki",
        "ke",
        "ko",
        "aur",
        "mein",
        "par",
        "se",
        "hota",
        "hoti",
        "hote",
        "samjhao",
        "batao",
        "kaise",
        "kyon",
        "kyu",
        "aasan",
        "mujhe",
        "mera",
        "meri",
        "mere",
        "क्या",
        "है",
        "का",
        "की",
        "के",
        "को",
        "और",
        "में",
    }
)

INTENT_PATTERNS = [
    (
        "historical",
        re.compile(
            r"\b(pyq|pyqs|previous year|historical|past paper|aipmt|neet 20\d\d)\b",
            re.I,
        ),
    ),
    (
        "progress",
        re.compile(
            r"\b(my recent|my mistakes?|my progress|my weak|my score|my mastery|my plan|mera progress|meri galti)\b",
            re.I,
        ),
    ),
    (
        "formula",
        re.compile(
            r"\b(formula|sutra|equation|unit|units|dimension|dimensions|relation|law)\b|=",
            re.I,
        ),
    ),
    (
        "numerical",
        re.compile(
            r"\b(numerical|numericals|calculate|compute|solve|value of|how many|find the)\b",
            re.I,
        ),
    ),
    (
        "misconception",
        re.compile(
            r"\b(misconception|common mistake|trap|wrong|confuse|galti|galat)\b", re.I
        ),
    ),
    (
        "comparison",
        re.compile(
            r"\b(difference|compare|versus|vs|distinguish|contrast|antar|fark)\b", re.I
        ),
    ),
    (
        "prerequisite",
        re.compile(
            r"\b(prerequisite|before learning|foundation|base topic|what should i learn)\b",
            re.I,
        ),
    ),
    (
        "diagram",
        re.compile(r"\b(diagram|graph|curve|plot|ray diagram|chart|figure)\b", re.I),
    ),
    (
        "revision",
        re.compile(r"\b(revise|revision|quick summary|recap|flashcard)\b", re.I),
    ),
    (
        "reaction",
        re.compile(
            r"\b(reaction|reagent|mechanism|product|oxidation|reduction|nitration|titration)\b",
            re.I,
        ),
    ),
    (
        "definition",
        re.compile(
            r"\b(define|definition|what is|kya hai|paribhasha|meaning of)\b", re.I
        ),
    ),
]

SUBJECT_HINTS = {
    "Physics": frozenset(
        {
            "ohm",
            "voltage",
            "current",
            "resistance",
            "resistor",
            "kirchhoff",
            "wheatstone",
            "lenz",
            "faraday",
            "inductance",
            "transformer",
            "lcr",
            "resonance",
            "zener",
            "diode",
            "rectifier",
            "photodiode",
            "led",
            "capacitor",
            "dielectric",
            "dipole",
            "coulomb",
            "gauss",
            "biot",
            "ampere",
            "solenoid",
            "tesla",
            "weber",
            "shm",
            "pendulum",
            "wave",
            "beat",
            "organ",
            "pipe",
            "doppler",
            "prism",
            "mirror",
            "lens",
            "tir",
            "brewster",
            "ydse",
            "interference",
            "diffraction",
            "photoelectric",
            "threshold",
            "bohr",
            "debroglie",
            "rutherford",
            "fission",
            "fusion",
            "projectile",
            "centripetal",
            "friction",
            "banked",
            "impulse",
            "momentum",
            "collision",
            "torque",
            "inertia",
            "kepler",
            "gravity",
            "satellite",
            "bernoulli",
            "stokes",
            "terminal",
            "capillary",
            "isothermal",
            "adiabatic",
            "zeroth",
            "carnot",
            "equipartition",
            "velocity",
            "acceleration",
            "kinetic",
            "harmonic",
            "displacement",
            "modulus",
        }
    ),
    "Chemistry": frozenset(
        {
            "mole",
            "molarity",
            "molality",
            "stoichiometry",
            "limiting",
            "empirical",
            "enthalpy",
            "entropy",
            "gibbs",
            "hess",
            "mayer",
            "raoult",
            "colligative",
            "osmotic",
            "vant",
            "equilibrium",
            "quotient",
            "buffer",
            "henderson",
            "hydrolysis",
            "ksp",
            "solubility",
            "ph",
            "pka",
            "redox",
            "nernst",
            "kohlrausch",
            "conductivity",
            "arrhenius",
            "activation",
            "molecularity",
            "catalyst",
            "rydberg",
            "heisenberg",
            "quantum",
            "aufbau",
            "hund",
            "pauli",
            "lattice",
            "lewis",
            "vsepr",
            "hybridization",
            "dipole",
            "bf3",
            "co2",
            "nh3",
            "nf3",
            "permanganate",
            "dichromate",
            "kmno4",
            "k2cr2o7",
            "lanthanoid",
            "ligand",
            "chelation",
            "isomer",
            "kjeldahl",
            "carius",
            "liebig",
            "dumas",
            "alkane",
            "alkene",
            "alkyne",
            "benzene",
            "carbocation",
            "phenol",
            "ether",
            "amine",
            "diazonium",
            "sandmeyer",
            "peptide",
            "protein",
            "phenolphthalein",
            "titration",
            "cfc",
            "ddt",
            "ch3cl",
            "ch3f",
            "molar",
        }
    ),
    "Biology": frozenset(
        {
            "cell",
            "organelle",
            "mitochondrion",
            "mitochondria",
            "ribosome",
            "golgi",
            "lysosome",
            "chloroplast",
            "prokaryote",
            "eukaryote",
            "mitosis",
            "meiosis",
            "enzyme",
            "km",
            "vmax",
            "competitive",
            "inhibitor",
            "photosynthesis",
            "calvin",
            "rubisco",
            "c3",
            "c4",
            "glycolysis",
            "krebs",
            "fermentation",
            "rq",
            "auxin",
            "gibberellin",
            "cytokinin",
            "aba",
            "ethylene",
            "alveoli",
            "haemoglobin",
            "bohr",
            "cardiac",
            "pulmonary",
            "nephron",
            "sarcomere",
            "actin",
            "myosin",
            "neuron",
            "depolarization",
            "saltatory",
            "insulin",
            "glucagon",
            "adh",
            "apomixis",
            "polyembryony",
            "spermatogenesis",
            "oogenesis",
            "ovulation",
            "menstrual",
            "luteal",
            "corpus",
            "luteum",
            "blastocyst",
            "implantation",
            "zift",
            "gift",
            "iut",
            "iud",
            "codominance",
            "linkage",
            "recombination",
            "hardy",
            "weinberg",
            "thalassaemia",
            "sickle",
            "klinefelter",
            "turner",
            "codon",
            "operon",
            "lac",
            "dna",
            "rna",
            "vaccination",
            "colostrum",
            "iga",
            "opioid",
            "cocaine",
            "cyclosporin",
            "trichoderma",
            "monascus",
            "statin",
            "aspergillus",
            "bt",
            "rnai",
            "geac",
            "biopiracy",
            "logistic",
            "npp",
            "gpp",
            "pyramid",
            "biodiversity",
            "viroid",
            "lichen",
            "gymnosperm",
            "angiosperm",
            "endosperm",
            "bryophyte",
            "pteridophyte",
            "tendon",
            "ligament",
            "echinoderm",
        }
    ),
}

# Protected symbolic/formula tokens extracted verbatim before word splitting.
SYMBOL_RE = re.compile(
    r"(?:v\s*=\s*i\s*r|f\s*=\s*m\s*a|p\s*v\s*=\s*n\s*r\s*t|e\s*=\s*m\s*c[²2]|Δ[a-zA-Z]|"
    r"\b(?:k_?sp|pk_?a|k_?m|v_?max|e_?a|h[₂2]so[₄4]|kmno[₄4]|k[₂2]cr[₂2]o[₇7]|"
    r"co[₂2]|bf[₃3]|nh[₃3]|nf[₃3]|ch[₃3]cl|ch[₃3]f|nahco[₃3]|h[₃3]po[₂2]|so[₂2]|o[₂2]|"
    r"n[₂2]|c[₃3]|c[₄4])\b|na\+|k\+|ca2\+|fe2\+|zn2\+|sc3\+|cr3\+|mn2\+)",
    re.I,
)


def _normalize_formula_token(raw: str) -> str:
    sub_map = str.maketrans("₀₁₂₃₄₅₆₇₈₉²³", "012345678923")
    return re.sub(
        r"\s+", "", unicodedata.normalize("NFKC", raw).translate(sub_map).casefold()
    )


@dataclass(frozen=True)
class QueryProfile:
    original: str
    normalized: str
    tokens: tuple[str, ...]
    expanded_tokens: tuple[str, ...]
    symbols: tuple[str, ...]
    intent: str
    subject_hint: str | None
    is_hinglish: bool


# Clearly non-academic domains that can collide on generic English words like "transfer" or "energy".
OFF_TOPIC_DOMAIN_RE = re.compile(
    r"\b(cricket|football|soccer|premier league|world cup|ipl|fifa|nba|batting|bowling|"
    r"biryani|masala dosa|chutney|recipe|cooking|pizza|burger|"
    r"stock market|mutual fund|cryptocurrency|bitcoin|dividend|"
    r"box office|movie ticket|netflix|bollywood|hollywood|"
    r"flight ticket|coupon code|discount code|hotel booking|"
    r"gaming laptop|gpu benchmark|iphone|smartwatch strap|"
    r"guitar chord|jazz improvisation)\b",
    re.I,
)


def is_clearly_off_topic(query: str, profile: QueryProfile | None = None) -> bool:
    """Return True when query matches non-academic domains without scientific symbols."""
    prof = profile or understand_query(query)
    if prof.symbols:
        return False
    return bool(OFF_TOPIC_DOMAIN_RE.search(query)) and prof.subject_hint is None


def _is_hinglish(raw_words: list[str]) -> bool:
    markers = {
        "kya",
        "hai",
        "ka",
        "ki",
        "ke",
        "ko",
        "aur",
        "mein",
        "par",
        "se",
        "hota",
        "hoti",
        "hote",
        "samjhao",
        "batao",
        "kaise",
        "kyon",
        "kyu",
        "aasan",
        "mera",
        "meri",
        "mere",
        "galti",
        "antar",
        "fark",
        "sutra",
        "niyam",
        "vidyut",
        "dhara",
        "pratirodh",
        "koshika",
        "vibhajan",
    }
    return any(w in markers for w in raw_words)


def understand_query(query: str) -> QueryProfile:
    """Parse query safely while preserving original text and scientific distinctions."""
    cleaned = unicodedata.normalize("NFKC", query).strip()
    symbols = tuple(
        dict.fromkeys(
            _normalize_formula_token(m.group(0)) for m in SYMBOL_RE.finditer(cleaned)
        )
    )
    folded = cleaned.casefold()
    # Preserve key multi-word scientific phrases as aliases without losing words.
    phrase_boosts: list[str] = []
    for phrase, replacement in (
        ("potential difference", "voltage"),
        ("total internal reflection", "tir total internal reflection"),
        ("ohm's law", "ohm law"),
        ("ohms law", "ohm law"),
        ("current aur voltage", "ohm law current voltage resistance"),
        ("voltage aur current", "ohm law current voltage resistance"),
        ("current and voltage", "ohm law current voltage resistance"),
        ("voltage and current", "ohm law current voltage resistance"),
        ("hardy-weinberg", "hardy weinberg"),
        ("hardy weinberg", "hardy weinberg"),
        ("van't hoff", "vant hoff"),
        ("van 't hoff", "vant hoff"),
        ("first order", "first order"),
        ("second law", "second law"),
        ("half life", "half life"),
        ("bond order", "bond order"),
        ("mean free path", "mean free path"),
        ("vital capacity", "vital capacity"),
        ("cardiac output", "cardiac output"),
        ("double fertilisation", "double fertilization"),
        ("double fertilization", "double fertilization"),
        ("competitive inhibitor", "competitive inhibitor"),
        ("limiting reagent", "limiting reagent"),
        ("corpus luteum", "corpus luteum"),
        ("lh surge", "lh surge ovulation"),
        ("de broglie", "debroglie wavelength"),
        ("acid rain", "acid rain"),
        ("evil quartet", "evil quartet biodiversity"),
    ):
        if phrase in folded:
            phrase_boosts.extend(replacement.split())

    raw_words = re.findall(r"[\w\u0900-\u097f]+", folded)
    hinglish = _is_hinglish(raw_words)
    expanded: list[str] = []
    core: list[str] = []
    for w in raw_words:
        mapped = QUERY_ALIASES.get(w, w)
        if w not in QUERY_STOP and len(w) >= 2:
            core.append(w)
        for tok in mapped.split():
            if tok not in QUERY_STOP and len(tok) >= 2:
                expanded.append(tok)
    for tok in phrase_boosts:
        if tok not in QUERY_STOP and len(tok) >= 2:
            expanded.append(tok)
    # Also normalize light English plurals (safe suffix strip for >=5-char ASCII words)
    norm_tokens: list[str] = []
    for tok in expanded:
        norm_tokens.append(tok)
        if (
            tok.isascii()
            and len(tok) >= 5
            and tok.endswith("s")
            and not tok.endswith(("ss", "us", "is"))
        ):
            norm_tokens.append(tok[:-1])
        if tok.isascii() and len(tok) >= 7 and tok.endswith("es") and tok[-3] in "sxzo":
            norm_tokens.append(tok[:-2])
    # Deduplicate preserving order
    core_t = tuple(dict.fromkeys(core))
    exp_t = tuple(dict.fromkeys(norm_tokens + list(symbols)))

    # Intent classification (first high-signal match)
    intent = "explanation"
    for name, pattern in INTENT_PATTERNS:
        if pattern.search(cleaned):
            intent = name
            break

    # Subject hint (only if a clear winner exists)
    token_set = set(exp_t)
    scores = {subj: len(token_set & vocab) for subj, vocab in SUBJECT_HINTS.items()}
    best_subj, best_score = max(scores.items(), key=lambda kv: kv[1])
    second_score = sorted(scores.values(), reverse=True)[1]
    subject_hint = best_subj if best_score >= 1 and best_score > second_score else None

    return QueryProfile(
        original=query,
        normalized=" ".join(exp_t),
        tokens=core_t,
        expanded_tokens=exp_t,
        symbols=symbols,
        intent=intent,
        subject_hint=subject_hint,
        is_hinglish=hinglish,
    )


def edit_distance_one(a: str, b: str) -> bool:
    """Fast O(n) check for Levenshtein distance <= 1 (safe typo tolerance)."""
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if a == b:
        return True
    i = j = diffs = 0
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
        else:
            diffs += 1
            if diffs > 1:
                return False
            if la > lb:
                i += 1
            elif lb > la:
                j += 1
            else:
                i += 1
                j += 1
    return diffs + (la - i) + (lb - j) <= 1


def expand_typos(tokens: tuple[str, ...], vocabulary: set[str]) -> list[str]:
    """Expand unknown >=5-char ASCII query tokens using exact distance-1 vocab hits."""
    extras: list[str] = []
    for tok in tokens:
        if tok in vocabulary or not tok.isascii() or len(tok) < 5 or not tok.isalpha():
            continue
        first = tok[0]
        # Bounded prefix-bucket scan keeps latency sub-millisecond
        matches = [
            v
            for v in vocabulary
            if len(v) >= 4
            and abs(len(v) - len(tok)) <= 1
            and v[0] == first
            and edit_distance_one(tok, v)
        ]
        extras.extend(matches[:2])
    return extras
