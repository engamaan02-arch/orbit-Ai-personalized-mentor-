# Priority acquisition matrix

This is a proposed minimum for **one fresh diagnostic run** on a narrow slice. The labels come from [map2](../examples/syllabus/nmc-2026.json), an internal grouping of a 2026 reference that remains provisional for 2027. See [academic validation](ACADEMIC_VALIDATION.md) and [source provenance](SYLLABUS_SOURCES.md). No current candidate has independent academic sign-off.

## P0 · Establish one reviewed target in each subject

Use three independently reviewed families per target. Each count represents a separate item. The three roles are acquisition goals. The engine can assign any fresh Diagnostic family to any stage, so every item must work without an earlier explanation.

|Subject and unit|Internal topic|Objective and stable ID|Distinct families|Baseline|Investigation|Confirmation|Eligible|Missing|Review focus|
|---|---|---|---:|---:|---:|---:|---:|---:|---|
|Physics 12 · DC circuits|Conduction|Apply Ohm’s law to a resistor · ohm|3|1|1|1|0|3|Units, graph axes and fixed temperature assumptions|
|Chemistry 1 · Chemical quantities|Chemical laws and amount|Convert mass to amount · mole|3|1|1|1|0|3|Prefixes, dimensional cancellation and independence of variants|
|Biology 3 · Cells|Cell architecture|Match organelles to functions · cell|3|1|1|1|0|3|Resolve scope, organism context and whether the functions measure a common objective|

**Nine approved families required, zero eligible.** The [candidate CSV](../examples/diagnostic_candidates.csv) contains nine original AI-authored drafts for specialist review. They are outside the database. A different stem or code does not prove independence. Replace variants if the reviewer finds shared reasoning or leakage. The current Demo has six Diagnostic families and cannot support all three stages after repeated misses.

## P1 · Conditional prerequisite pilot

There is no reviewed required edge entering a P0 objective. Do not reverse a candidate dependency to make a probe appear. For a later authorized pilot of the investigation itself, verify each of the following possible applied targets and its edge. Keep the baseline focused on the intended target during testing. The selector may sample a foundation first.

|Subject and unit|Topic and target|Proposed reviewed foundation|Baseline|Investigation|Confirmation|Fresh probe|Eligible / missing|Required review|
|---|---|---|---:|---:|---:|---:|---|---|
|Physics 12|Resistor networks · equivalent resistance in parallel · p12-3|ohm|1|1|1|1|0 / 4|Verify the task needs reasoning from voltage and current|
|Chemistry 1|Composition and reactions · product yield · c1-4|mole|1|1|1|1|0 / 4|Require conversion from mass for this link|
|Biology 3|Cell architecture · respiration · b3-3|cell|1|1|1|1|0 / 4|Review whether mitochondrial identification is the precise prerequisite|

Reserve four fresh families per proposed path for this scenario, including a separate foundation probe. Allow more inventory for repeat users and foundation confirmation. Defaults permit one probe per program, not all three simultaneously. Acquire guided, corrective retest and delayed families separately under the [acquisition plan](CONTENT_ACQUISITION_PLAN.md).

## Intake

1. Use reviewer-authored originals with a written grant, or independently licensed material whose rights holder explicitly permits the intended uses. No external rights-cleared question collection was identified in the repository. Public syllabus references establish scope only.
2. For these drafts register the source code `pilot-candidates` as **AI candidate** only after documenting actual provenance and import and storage permissions. Record the applicable syllabus ID and keep verification and redistribution off until substantiated. Do not reuse Demo source approvals.
3. Run `python manage.py import_questions examples/diagnostic_candidates.csv --dry-run` in a disposable environment with the concepts and source registered. A missing reference must fail. Use the [import workflow](QUESTION_IMPORT_GUIDE.md) after resolving all errors. Imported items enter Pending.
4. Have a qualified specialist independently solve each item, check distractors, explanation, difficulty, family overlap, mapping and suitability across stages. Review every placement and required edge independently. Apply [the checklist](ACADEMIC_REVIEW_CHECKLIST.md). Retain reviewer evidence and rights records.
5. Inspect policy inventory, run a supervised isolated trial and authorize a versioned policy only after sign-off. No real academic pilot can proceed yet.

The [P0 reviewer packet](ACADEMIC_REVIEWER_PACKET.md) contains independent worksheets, proposed keys, screening observations and decision fields. All nine remain unapproved.
