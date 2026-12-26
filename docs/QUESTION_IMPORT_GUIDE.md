# Question import

Use a migrated database. From /admin/study/question/ choose **Import questions**. Download [CSV](../examples/template.csv) or [JSON](../examples/template.json). The [CSV example](../examples/demo.csv) and [JSON example](../examples/demo.json) describe the same unverified question. Try one format in a disposable database with seed_demo installed. The second equivalent import will be flagged as a duplicate.

## Format

Use flat UTF-8 records up to 1,000 rows and 1,000,000 bytes. JSON uses an array of objects. CSV uses a header row and proper quoting for commas or line breaks. Fill in all required values. Question and source IDs are case-sensitive slugs. Use text for choices, even numbers.

|Required column|Meaning|
|---|---|
|code|New stable question identifier. Create new versions via Review.|
|family|Global exposure group. Share across translations and simple numerical variants.|
|concept|Existing primary concept code|
|reference|Existing source code with explicit import and storage rights|
|source|Specific reference, edition or section if known|
|purpose|Diagnostic, Guided, Practice, Retest, Retention, Sectional, Mock or Simulation|
|difficulty|Easy, Medium, Hard or Unknown|
|language|English, Hindi or Hinglish|
|stem|Student-facing question without an answer annotation|
|a, b, c, d|Four distinct canonical choices|
|answer|A, B, C or D in file order|
|explanation|Detailed solution for review after submission|

Optional fields are topic, secondary and prerequisites (each accepts pipe-separated distinct concept codes, excluding the primary concept), skill, kind (Single MCQ), seconds (1–86400), short, notation (Plain or TeX), diagram, reserved, shuffle_safe and authoring (Human, AI, Transcribed or Demo). Use true or false for flags. Mock and Simulation require reserved=true. Sectional can be reserved. References supply the syllabus. Missing secondary tags are allowed. Use shuffle_safe only when all options are independent of their positions.

## Preview and confirmation

Choose **Validate & preview**. Errors block the whole file. Warnings require human consideration. Informational rows identify candidates. Download the JSON validation report before leaving. Fix bad rows and preview again. The signed preview belongs to the staff account and expires after 30 minutes. **Confirm import to Pending** validates again inside an atomic transaction. Committed batch IDs, operators, counts and reports appear under Import history. Repeated submission of the same confirmed bytes and format returns the same batch. A fresh preview of existing IDs reports duplicates. Drafts, dry runs and failed imports never publish content. Failed previews do not store a permanent batch.

## Terminal

```sh
source .venv/bin/activate
python manage.py import_questions examples/demo.csv --dry-run
python manage.py import_questions examples/demo.json --dry-run
python manage.py import_questions examples/demo.csv
```

Type IMPORT at the prompt only after checking the preview. For an explicitly approved local batch, --confirm skips the interactive prompt. This still creates Pending candidates. The operator is recorded as local CLI. The command has no approval switch. Uploading state, reviewer or unrecognized keys is an error.

Admin version export is a JSON audit snapshot including keys and metadata, not an upload template. Keep it private. To create a new candidate use the templates. Do not include personal records, credentials or material outside documented permissions.
