from django.core.management.base import BaseCommand
from django.db import transaction

from study.models import AcademicSource, Concept, Question

# Correct option first in source only. Vary its delivered position.
BANK = [
    (
        "ohm",
        "Physics",
        "Current electricity",
        "Ohm’s law",
        "Draw a resistor. Label V and I, then rearrange V = IR and check the units.",
        """A 6 Ω resistor has 12 V across it. Current?|2 A|6 A|72 A|0.5 A|I = V/R = 12/6 = 2 A.
At constant resistance, voltage triples. Current becomes…|Triple|Half|Unchanged|One third|I is proportional to V for fixed R.
Which ratio gives resistance for nonzero current?|V/I|I/V|VI|V + I|Divide V = IR by I.
Which unit equals one ohm?|V/A|A/V|VA|A²|Resistance measures volts per ampere.
A 200 mA current flows through 15 Ω. Find the potential drop.|3 V|3000 V|75 V|0.3 V|200 mA = 0.2 A. Multiply by 15 Ω.
A straight graph has V vertically and I horizontally. Its slope represents…|Resistance|Power|Charge|Conductance|Slope is change in voltage divided by change in current.
A resistor is replaced by twice its resistance at the same voltage. Current becomes…|Half|Double|Four times|Unchanged|At fixed voltage I varies inversely with R.
Which second reading fits an unchanged ohmic wire initially at 2 V and 1 A?|6 V and 3 A|6 V and 2 A|3 V and 6 A|4 V and 1 A|Both readings must have V/I = 2 Ω.""",
    ),
    (
        "mole",
        "Chemistry",
        "Some basic concepts",
        "Molar mass",
        "Write mass, amount and molar mass with units. Cancel units before substituting.",
        """How many moles are in 36 g of water at 18 g/mol?|2|18|648|0.5|Divide 36 g by 18 g/mol.
Equal masses of two pure substances are compared. Which contains more moles?|Lower molar mass|Higher molar mass|Both equal|Depends only on colour|At fixed mass n = m/M.
Which expression gives mass from n moles and molar mass M?|nM|n/M|M/n|n + M|mol multiplied by g/mol gives g.
Using C = 12 and O = 16, find the molar mass of CO₂ in g/mol.|44|28|32|40|Add 12 and twice 16.
A 0.25 mol sample weighs 10 g. Its molar mass in g/mol?|40|2.5|4|0.025|M = m/n = 10/0.25.
Which sample contains one mole? Values give mass and molar mass.|32 g at 32 g/mol|20 g at 40 g/mol|4 g at 2 g/mol|1 g at 10 g/mol|One mole has mass numerically equal in grams to M in g/mol.
Find the mass of 500 mmol of a substance with M = 60 g/mol.|30 g|120 g|30000 g|3 g|500 mmol is 0.5 mol. Multiply by 60.
Equal amounts in moles of A and B have masses in ratio 3 to 2. Ratio of their molar masses?|3 to 2|2 to 3|1 to 1|9 to 4|Dividing each mass by the same mole count preserves the ratio.""",
    ),
    (
        "cell",
        "Biology",
        "Cell structure",
        "Organelle functions",
        "Sketch a cell from memory. Match each organelle to a function and contrast two similar roles.",
        """Where are polypeptides assembled during translation?|Ribosomes|Lysosomes|Centrioles|Vacuoles|Ribosomes join amino acids during translation.
Which organelle usually contains most DNA in a plant cell?|Nucleus|Golgi apparatus|Vacuole|Lysosome|The nuclear chromosomes hold most of the DNA.
What makes rough ER appear rough?|Bound ribosomes|Cristae|Chlorophyll|Cellulose|Ribosomes attach to the cytosolic surface.
Which organelle contains digestive enzymes active at acidic pH in animal cells?|Lysosome|Nucleolus|Centrosome|Ribosome|Lysosomal hydrolases break down cellular material.
A secreted protein leaves the ER. Which organelle typically modifies and sorts it next?|Golgi apparatus|Mitochondrion|Nucleus|Peroxisome|The Golgi processes and sorts secretory cargo.
Which membrane hosts the respiratory electron transport chain in mitochondria?|Inner membrane|Outer membrane|Nuclear envelope|Tonoplast|Respiratory complexes are embedded in the inner mitochondrial membrane.
Which structure helps maintain turgor by storing cell sap in a mature plant cell?|Central vacuole|Nucleolus|Ribosome|Golgi stack|Water entering the vacuole helps sustain turgor.
A leaf cell loses its chloroplasts. Which process is most directly lost?|Photosynthesis|Translation|Glycolysis|DNA replication in the nucleus|Chloroplasts carry out photosynthesis in leaf cells.""",
    ),
]


class Command(BaseCommand):
    @transaction.atomic
    def handle(self, **kwargs):
        AcademicSource.objects.get_or_create(
            code="orbit-demo",
            defaults=dict(
                name="Orbit samples",
                provider="Orbit",
                category="Demo",
                reference="Local unverified examples",
                syllabus="demo-v1",
                can_import=True,
                can_store=True,
            ),
        )
        for code, subject, chapter, name, task, rows in BANK:
            concept, _ = Concept.objects.get_or_create(
                code=code,
                defaults=dict(subject=subject, chapter=chapter, name=name, task=task),
            )
            for i, row in enumerate(rows.splitlines()):
                stem, *options, explanation = row.split("|")
                key = [1, 3, 2, 0, 2, 1, 0, 3][i]
                options.insert(key, options.pop(0))
                Question.objects.get_or_create(
                    family=f"demo-{code}-{i}",
                    version=1,
                    stem=stem,
                    defaults=dict(
                        concept=concept,
                        purpose=["Diagnostic", "Guided", "Retest", "Retention"][i // 2],
                        state="Demo",
                        reference_id="orbit-demo",
                        authoring="Demo",
                        shuffle_safe=True,
                        source="Original unverified sample",
                        options=options,
                        key=key,
                        explanation=explanation,
                    ),
                )
