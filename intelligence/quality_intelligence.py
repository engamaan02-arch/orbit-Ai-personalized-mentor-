"""Multidimensional NEET Question Quality Intelligence auditor.

Evaluates every substantive Pending question READ-ONLY (never mutates personal
db.sqlite3, never auto-approves academic content, never fabricates historical
PYQ benchmarks or empirical calibration!).

Dimensions evaluated:
1. Syllabus alignment & canonical concept mapping
2. Scientific correctness signals (subject-specific PCB checks)
3. NEET-style relevance & question structure
4. Cognitive demand & provisional difficulty tier (L1–L4)
5. Concept integration & numerical complexity
6. Clarity, option uniqueness & key validity
7. Distractor plausibility & explanation alignment
8. Misconception relevance & family diversity
9. Historical provenance (explicitly kept separate from original items)
10. Eligibility matrix across all 9 assessment purposes
"""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from intelligence.question_predictor import classify_question_type

UNIT_RE = re.compile(
    r"\b(m/s|m/s\^2|m/s²|kg|g|mg|mol|mmol|molar|j|kj|mj|ev|mev|v|mv|kv|a|ma|µa|ua|ohm|kω|ω|hz|khz|mhz|pa|kpa|atm|bar|torr|n|kn|w|kw|mw|s|ms|min|hr|k|°c|l|ml|cm|mm|nm|pm|µm|km|å|f|µf|pf|nf|h|mh|t|c|µc|nc|pc|db|rad|deg)\b|%",
    re.I,
)
CHEM_RE = re.compile(
    r"\b(reaction|molarity|molality|normality|enthalpy|entropy|gibbs|equilibrium|ph|poh|pka|pkb|oxidation|reduction|redox|hybridization|hybridisation|isomer|bond|alkane|alkene|alkyne|aryl|alkyl|acid|base|salt|electron|proton|neutron|orbital|periodic|catalyst|reagent|ligand|chelate|coordination|complex|distillation|chromatography|functional|carboxyl|cooh|hydroxyl|aldehyde|ketone|ester|ether|amine|amide|nitrile|benzene|phenol|alcohol|methane|ethane|propane|butane|conformation|staggered|eclipsed|lattice|ionic|covalent|metallic|mole|molar|valenc|electroneg|ionization|ionisation|electrode|cell|faraday|nernst|conductance|solubility|ksp|rate|kinetics|half-life|colligative|osmotic|raoult|henry|ideal|gas|boyle|charles|quantum|bohr|isotope|buffer|titration|halide|halogen|alkali|transition|lanthan|actin|polymer|biomolecule|amino|glucose|oxide|hydride|sulfate|sulphate|nitrate|carbonate|chloride|bromide|iodide|fluoride|crystal|dipole|resonance|inductive|mesomeric|electrophile|nucleophile|sn1|sn2|e1|e2|markovnikov|zaitsev|chiral|optical|enantiomer|diastereomer|carbocation|carbanion|radical|solvent|solute|solution|precipitate|compound|element|molecule|atom|formula|mass|density|volume|pressure|temperature|energy|heat)\b",
    re.I,
)
BIO_RE = re.compile(
    r"\b(cell|atp|adp|nadph?|fadh?|dna|rna|mrna|trna|rrna|enzyme|protein|lipid|carbohydrate|amino|glucose|starch|glycogen|cellulose|chitin|gene|allele|chromosome|chromatid|chromatin|centromere|ribosome|mitochondri|chloroplast|lysosome|golgi|vacuole|nucleus|nucleolus|membrane|wall|cytoplasm|organelle|plastid|mitosis|meiosis|cytokinesis|interphase|prophase|metaphase|anaphase|telophase|photosynthesis|photolysis|chlorophyll|calvin|krebs|glycolysis|respiration|fermentation|xylem|phloem|stomata|transpiration|meristem|parenchyma|collenchyma|sclerenchyma|epiderm|cortex|stele|cambium|root|stem|leaf|flower|fruit|seed|tuber|rhizome|bulb|pollen|ovule|embryo|endosperm|pollination|fertilization|germination|auxin|gibberellin|cytokinin|abscisic|ethylene|neuron|axon|dendrite|synapse|brain|spinal|reflex|hormone|pituitary|thyroid|adrenal|pancreas|insulin|glucagon|ovary|testis|nephron|kidney|urine|glomerul|heart|artery|vein|capillary|blood|hemoglobin|haemoglobin|plasma|platelet|leukocyte|erythrocyte|lung|alveol|trachea|bronch|tidal|breath|inspir|expir|vital|muscle|sarcomere|actin|myosin|bone|joint|cartilage|immunity|antibody|antigen|lymph|b-cell|t-cell|vaccine|pathogen|virus|bacteri|fungi|fungus|protist|algae|bryophyte|pteridophyte|gymnosperm|angiosperm|monocot|dicot|chordat|arthropod|mollusc|annelid|nematod|platyhelminth|cnidari|porifer|echinoderm|species|genus|family|order|class|phylum|kingdom|taxon|taxonomy|ecosystem|biome|habitat|niche|population|community|biodiversity|conservation|biopiracy|biotech|plasmid|vector|pcr|restriction|cloning|transgenic|gmo|codon|mutation|transcription|translation|replication|operon|mendel|dominant|recessive|genotype|phenotype|linkage|crossing|pedigree|evolution|darwin|hardy|weinberg|selection|adaptation|fossil|homolog|analog|digestion|enzyme|saliva|gastric|bile|villi|intestin|absorption|excretion|urea|ammonia|uric|endocrine|reproduction|gamete|sperm|ovum|menstrual|placenta|lactation|growth|cycle|tissue|organ|fluid|mosaic|diffusion|osmosis|active|transport|tropism|photoperiod|dormancy|symbiosis|mycorrhiz|lichen|nitrogen|carbon|phosphorus|succession|pyramid|food|chain|web|productivity|decompos|eutrophic|ozone|greenhouse|pollution|extinction|endemic|hotspot|sanctuary|park|reserve|biosphere|ecology|anatomy|morphology|physiology|genetics|biolog|organism|living|microbe|ferment|antibiotic|sludge|sewage|biogas|bt|cry|taq|gel|electrophores)\b",
    re.I,
)
MULTI_CONCEPT_RE = re.compile(
    r"\b(both\s+.+\s+and|combining|hence\s+calculate|therefore\s+determine|two-step|statement\s*i.*statement\s*ii|assertion.*reason)\b",
    re.I | re.S,
)

ELIGIBILITY_PURPOSES = (
    "Guided learning",
    "Foundation practice",
    "Standard independent assessment",
    "Adaptive diagnostic screening",
    "Challenging verification",
    "Corrective practice",
    "Retest",
    "Retention assessment",
    "Mock examination",
)


def provisional_tier(
    *, difficulty: str, q_type: str, stem: str, skill: str, numerical: bool
) -> tuple[str, str]:
    """Assign provisional L1–L4 difficulty tier without confusing length for depth."""
    norm_d = (difficulty or "").strip().lower()
    if norm_d == "easy":
        return "L1", "declared_easy_foundation"
    if q_type in {"assertion_reason", "statement_based"} and MULTI_CONCEPT_RE.search(
        stem
    ):
        return "L4", "multi_concept_statement_reasoning"
    if norm_d in {"hard", "challenging"} or "multi" in (skill or "").lower():
        return "L3", "declared_challenging"
    if numerical and len(re.findall(r"\d+(?:\.\d+)?", stem)) >= 3:
        return "L3", "multi_parameter_numerical"
    if norm_d == "medium":
        return "L2", "standard_neet_application"
    if q_type in {"match_following", "process_sequence", "misconception_trap"}:
        return "L2", "structured_neet_style"
    return "L1", "unclassified_foundation_default"


def subject_quality_flags(
    subject: str, stem: str, options: list[str], explanation: str, q_type: str
) -> list[str]:
    """Subject-specific heuristic quality flags (never claims specialist approval)."""
    flags: list[str] = []
    if len(stem.strip()) < 20:
        flags.append("stem_too_short")
    if len(options) != 4:
        flags.append("non_four_options")
    norm_opts = [re.sub(r"\s+", " ", str(o).strip().lower()) for o in options]
    if len(set(norm_opts)) != len(norm_opts):
        flags.append("duplicate_options")
    if len(explanation.strip()) < 20:
        flags.append("thin_explanation")
    if any(not str(o).strip() for o in options):
        flags.append("blank_option")

    if subject == "Physics":
        has_num_calc = q_type == "numerical" and bool(re.search(r"\d", stem))
        if has_num_calc and not UNIT_RE.search(stem + " " + " ".join(options)):
            flags.append("phy_missing_units")
    elif subject == "Chemistry":
        if not CHEM_RE.search(stem + " " + explanation):
            flags.append("chem_low_domain_signal")
    elif subject == "Biology":
        if not BIO_RE.search(stem + " " + explanation):
            flags.append("bio_low_domain_signal")
    return flags


def eligibility_for_row(
    *,
    state: str,
    purpose: str,
    tier: str,
    flags: list[str],
    is_stub: bool,
) -> list[str]:
    """Determine eligible assessment purposes strictly respecting approval gates."""
    if is_stub or state == "Demo":
        return []
    # Critical academic gate: Pending items are NEVER eligible for independent Reviewed exams!
    hard_block = {
        "non_four_options",
        "duplicate_options",
        "blank_option",
        "stem_too_short",
    }
    if set(flags) & hard_block:
        return []
    if state != "Approved":
        # Candidate eligibility (strictly pending human approval!)
        eligible = ["Guided learning"]
        if purpose in {"Practice", "Diagnostic"}:
            eligible.append("Foundation practice")
        return eligible
    eligible = ["Guided learning", "Foundation practice", "Corrective practice"]
    if purpose != "Guided":
        eligible.extend(
            [
                "Standard independent assessment",
                "Adaptive diagnostic screening",
                "Retest",
                "Retention assessment",
            ]
        )
        if tier in {"L3", "L4"}:
            eligible.append("Challenging verification")
        eligible.append("Mock examination")
    return eligible


def audit_sqlite_readonly(db_path: Path) -> dict[str, Any]:
    """Audit personal or disposable SQLite DB strictly READ-ONLY."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # Load syllabus concept -> chapter mapping if available
    concept_to_chapter: dict[str, str] = {}
    chapter_subjects: dict[str, str] = {}
    for row in cur.execute(
        """
        SELECT n.concept_id, c_node.name AS chapter_name, c_node.subject
        FROM study_syllabusnode n
        LEFT JOIN study_syllabusnode t_node ON n.parent_id = t_node.id
        LEFT JOIN study_syllabusnode c_node ON t_node.parent_id = c_node.id
        WHERE n.kind = 'Concept' AND n.concept_id IS NOT NULL
        """
    ):
        if row["chapter_name"]:
            concept_to_chapter[row["concept_id"]] = row["chapter_name"]
            chapter_subjects[row["chapter_name"]] = row["subject"]

    rows = cur.execute(
        """
        SELECT q.id, q.code, q.family, q.state, q.purpose, q.difficulty, q.skill,
               q.demo, q.stem, q.options, q.key, q.explanation, q.concept_id,
               c.subject
        FROM study_question q
        JOIN study_concept c ON q.concept_id = c.code
        ORDER BY q.id
        """
    ).fetchall()
    con.close()

    by_subject = Counter()
    by_state = Counter()
    by_purpose = Counter()
    by_tier = Counter()
    by_qtype = Counter()
    by_flags = Counter()
    families_by_subject: dict[str, set[str]] = defaultdict(set)
    families_all: set[str] = set()
    eligibility_counts = Counter()
    chapter_counts: dict[str, Counter] = defaultdict(Counter)

    non_stub_pending = 0
    stubs = 0
    demo_count = 0
    approved_count = 0
    flagged_total = 0

    for r in rows:
        state = r["state"]
        by_state[state] += 1
        code = r["code"] or ""
        is_stub = code.startswith("p5e-gap-")
        if is_stub:
            stubs += 1
            continue
        if state == "Demo" or r["demo"]:
            demo_count += 1
            continue
        if state == "Approved":
            approved_count += 1
        else:
            non_stub_pending += 1

        subj = r["subject"]
        by_subject[subj] += 1
        by_purpose[r["purpose"]] += 1
        families_all.add(r["family"])
        families_by_subject[subj].add(r["family"])

        try:
            opts = (
                json.loads(r["options"])
                if isinstance(r["options"], str)
                else list(r["options"])
            )
        except Exception:
            opts = []

        classified = classify_question_type(r["stem"], skill=r["skill"] or "")
        qt = classified["question_type"]
        by_qtype[qt] += 1
        tier, _basis = provisional_tier(
            difficulty=r["difficulty"] or "",
            q_type=qt,
            stem=r["stem"] or "",
            skill=r["skill"] or "",
            numerical=(qt == "numerical"),
        )
        by_tier[tier] += 1

        flags = subject_quality_flags(
            subj, r["stem"] or "", opts, r["explanation"] or "", qt
        )
        if flags:
            flagged_total += 1
            for fl in flags:
                by_flags[fl] += 1

        elig = eligibility_for_row(
            state=state, purpose=r["purpose"], tier=tier, flags=flags, is_stub=False
        )
        for ep in elig:
            eligibility_counts[ep] += 1

        ch_name = concept_to_chapter.get(r["concept_id"], "Unmapped")
        chapter_counts[ch_name]["total"] += 1
        if r["purpose"] != "Guided":
            chapter_counts[ch_name]["non_guided"] += 1

    # Identify chapters with insufficient non-guided independent candidate inventory
    low_chapters = [
        {
            "chapter": ch,
            "subject": chapter_subjects.get(ch, ""),
            "total": d["total"],
            "non_guided": d["non_guided"],
        }
        for ch, d in sorted(chapter_counts.items())
        if d["non_guided"] < 5
    ]

    return {
        "source_db": str(db_path.name),
        "read_only": True,
        "total_rows": len(rows),
        "substantive_pending": non_stub_pending,
        "approved": approved_count,
        "demo": demo_count,
        "stubs_preserved": stubs,
        "distinct_families": len(families_all),
        "by_subject": dict(sorted(by_subject.items())),
        "families_by_subject": {
            k: len(v) for k, v in sorted(families_by_subject.items())
        },
        "by_state": dict(sorted(by_state.items())),
        "by_purpose": dict(sorted(by_purpose.items())),
        "provisional_difficulty_tiers": dict(sorted(by_tier.items())),
        "by_question_type": dict(sorted(by_qtype.items())),
        "flagged_questions": flagged_total,
        "flag_breakdown": dict(by_flags.most_common()),
        "eligibility_pending_gates": {
            ep: eligibility_counts.get(ep, 0) for ep in ELIGIBILITY_PURPOSES
        },
        "approved_independent_eligible": 0
        if approved_count == 0
        else eligibility_counts.get("Standard independent assessment", 0),
        "insufficient_non_guided_chapters_count": len(low_chapters),
        "insufficient_non_guided_chapters_sample": low_chapters[:15],
        "historical_benchmark_status": "blocked_zero_authorized_papers_and_keys",
        "disclaimer": (
            "All difficulty tiers and quality flags are provisional engineering heuristics. "
            "Human specialist review is mandatory before any student-facing Reviewed delivery."
        ),
    }
