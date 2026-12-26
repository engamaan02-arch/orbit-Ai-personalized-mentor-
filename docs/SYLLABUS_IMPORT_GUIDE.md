# Import one version

Requires study 0006_knowledge_graph. For existing workspaces follow [upgrade guidance](DEPLOYMENT.md) first. On a new empty development database follow the README including the demo seed. The [2026 mapping](../examples/syllabus/nmc-2026.json) explicitly references the existing ohm, mole and cell IDs. If missing, inspect and resolve the references before importing. Never reseed personal data to fix an import.

```sh
source .venv/bin/activate
python manage.py import_syllabus examples/syllabus/template.csv --dry-run
python manage.py import_syllabus examples/syllabus/template.json --dry-run
python manage.py import_syllabus examples/syllabus/nmc-2026.json --dry-run
python manage.py import_syllabus examples/syllabus/nmc-2026.json
```

The [CSV](../examples/syllabus/template.csv) and [JSON](../examples/syllabus/template.json) encode the same small example. Try them in a separate empty workspace. They share concept IDs with the full map. If one version already exists, confirm each overlapping concept before using reuse=yes in another version.

Staff can also open `/admin/study/syllabusversion/inventory/`, upload, inspect totals and confirm within 15 minutes. Preview executes the real validation and writes inside a transaction rolled back before returning. Confirmation revalidates signed data bound to the staff user. View permissions on the version, node and dependency models are required. Import additionally requires add permissions on these models and Concept. CLI access is trusted. Neither path grants approval.

## Schema

UTF-8, up to 4,000,000 bytes and 16,000 flat rows. JSON is an array. CSV uses the union of the keys as headers and empty cells for unused fields. Supply text or integers. Include a single Version row first. Parent levels are processed in order. Use unique slug codes within the version.

|type|Fields|
|---|---|
|Version|code, year, organization, title and url. Optional exam (default NEET UG), published as YYYY-MM-DD, lowercase SHA-256 checksum, expected_units|
|Subject|code, name and subject (Physics, Chemistry or Biology), no parent|
|Unit, Chapter, Topic|code, name, subject and parent node code in the immediately previous level|
|Concept|Same as Topic with a Topic parent and stable concept code in concept. Provide description as the assessable task for a new identity. Set reuse=yes only for an existing explicitly matched ID in the same subject|
|Edge|source and target stable concept codes, kind and rationale. Optional non-negative priority|

Nodes may carry position, citation, description, grade (11, 12 or 11/12), strand (Botany, Zoology, Physical, Organic or Inorganic) and an authorized resource URL. New concept names and their chapter names fit the existing 100-character catalog fields. Multiple placements can link the same concept. A repeated code for a placement is invalid. Ambiguous equivalence should use a separate ID pending review. Never infer equivalence from names.

The importer stops at the first error and rolls back the version, concepts and edges together. Identical normalized rows for the same version return the existing record. Other changes require a new version. Version records hold the input digest, operator and import date. Repeating an import does not reverse later review decisions.

## Staff workflow

1. Inspect the Draft under `/admin/study/syllabusversion/`. Review source provenance and inventory. Choose Provisional for a student preview.
2. Inspect `/admin/study/syllabusnode/` and `/admin/study/dependency/`. Review mappings and rationale separately. Archive children before parents. Reject incorrect links.
3. Compare two versions using Inventory. Review additions, removals, moves, renames, classification changes, description changes and changed concept identity before publishing. Archive or supersede old versions without deleting evidence.
4. Edit unpublished questions through the [question bank](CONTENT_REVIEW_WORKFLOW.md). Use Revise for delivered items. Add prerequisite tags only as context. The student map uses the existing workspace selection and assessment queue.

For map2 on a database containing map1, first verify stable identity for all overlapping concepts. In a separate input copy set reuse=yes on every confirmed existing Concept row, as done in the disposable preview. The shipped JSON targets a workspace with just the three original demo identities. Never apply the file to personal data without separate approval.
