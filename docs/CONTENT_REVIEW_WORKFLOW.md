# Human review workflow

## Setup
After the authorized local migration, create a separate administrator with `python manage.py createsuperuser` if needed. Log in at /admin/. Ordinary student accounts must never receive staff privileges. For delegated staff grant only needed permissions. Viewing the bank requires view_question, imports require add_question and review or correction requires the custom study.review_question permission. Source administration requires separate source permissions. Reviewers can see keys, so keep these roles private.

## Add manually
1. In Concepts create a stable slug, subject, chapter, micro-concept, scope version and corrective task. Avoid claiming official status for a local scope.
2. In Academic sources register the source, reference, provider, category, applicable exam, syllabus and known permission flags. Record the verification date and evidence only after checking the actual material. Public visibility alone grants nothing.
3. In Questions choose Add. Supply an unused code, family, concept, source, matching syllabus, purpose, metadata, stem and explanation. Enter options as a JSON list of four strings. Admin key is zero-based, so A is 0, B is 1, C is 2 and D is 3. Use only permitted diagrams. Save the draft.
4. Open Review. Inspect the student preview, original choices, key, reasoning, source and related candidates. Verify facts independently. Check units, ambiguity, distractors, translations, prerequisites and reuse rights. A correctly parsed question can still be academically wrong.
5. Record meaningful evidence. Pending queues a candidate. Request corrections returns eligible items to Draft. Rejected, Disputed and Archived exclude future delivery. Revise creates a higher version as a draft while preserving the original. Make a dispute explicit if the previous version must stop immediately.
6. Approved publishes eligible non-demo material. Demo publishes unverified examples only. The learner selects Reviewed for ordinary approved checks or Independent to consume reserved items. The learner needs a fresh family and eligible stage. Coverage shows shortages.

## Duplicates
Normalized text uses Unicode NFC, case folding and whitespace/operator normalization. Fingerprints include sorted options. Numerical stem shape ignores digit sequences and highlights likely variants. Formatting heuristics can overmatch case-sensitive scientific notation, so review manually. Exact import matches are blocked. Suspicious distinct items are preserved. Coverage lists unresolved candidates. Classify as Exact duplicate, Related question, Same question family, Independent question, Translation or Revised version. For equivalence, edit the unpublished family first. Simple number changes do not establish independence. An explicit independent or related decision requires justification. Translations stay in the original family. Use Revise for actual version lineage.

Review decisions and explanations appear in version history. Batch validation records are linked. Draft edits clear classifications. Frozen content cannot be edited in the question form. To change historical grades use [the controlled correction workflow](REGRADING.md).
