# Phase 3A · Content engine

Orbit remains a Django monolith. The content manager lives in Django Admin at /admin/study/question/. The student workspace has no import or approval controls. See [import](QUESTION_IMPORT_GUIDE.md), [review](CONTENT_REVIEW_WORKFLOW.md) and [corrections](REGRADING.md).

## Data flow

1. Register the concept and an authorized source. The existing Concept supplies subject, chapter and primary micro-concept. Question adds topic and secondary concept links.
2. Author a draft or preview UTF-8 CSV/JSON. The parser enforces bounds and column names. Structural validation checks choices, canonical key, metadata, references and common notation errors. SHA-256 fingerprints index normalized content. This does not establish academic accuracy.
3. Confirm an entire valid batch. One transaction creates an ImportBatch with findings and Pending questions. Each candidate has a stable code and version. Only a human reviewer can publish.
4. Resolve duplicate warnings. Review source rights, syllabus, wording, distractors, solution, family, difficulty, rotation safety and assessment purpose. ReviewEvent records decisions.
5. The learner selects a workspace. The server selects eligible unused families, validates the posted selection against the current queue, saves a fixed permutation and records the workspace on the attempt. Autosave uses revision numbers. Submission maps the displayed answer back to its canonical index.
6. The engine reads current evidence by workspace. Assisted and guessed checks do not close mistakes. Follow-up checks bind a specific issue. Corrections update effective grades and due dates through the audited correction service.
7. Admin coverage uses actual version counts and distinct families. Select a student ID with view-attempt access to exclude seen families. The four-stage gap test requires four independently assignable families across Diagnostic, Guided, Retest and Retention. Historical counts and eligible totals answer different questions. No official syllabus percentage is inferred.

## Selection policy

- Demo is the initial session selection. Only Demo state with demo provenance is delivered. Imported examples start Pending. Use the Demo decision to release them as unverified.
- Reviewed requires Approved, a recorded review, non-demo provenance and current source verification plus import, storage and redistribution permissions. Losing permissions removes future eligibility. Practice or ordinary sectional items can fill initial practice when no diagnostic is available. Retests and retention are stage-specific.
- Independent explicitly consumes one reserved Mock, Simulation or Sectional item at a time. No mock total, timing equivalence or readiness is implied. Leave this workspace unused if the learner needs to preserve all holdouts for later full-paper work. Ordinary modes exclude reserved families.
- Workspace changes are session-scoped. Resume an unfinished check before switching. User-family uniqueness applies across workspaces and revisions. Free time is shared, while history, issue counts and learning evidence are separate. External mocks remain self-reported.
- The inventory service accepts a purpose filter. It picks one eligible version per concept and purpose with a grouped database query. Indexed fields include code/version, family/reservation, state/purpose/concept, normalized content, numerical stem shape and workspace.

## Scientific content

Use inline TeX between \( and \), or display TeX between \[ and \] or double dollar signs. For example, \(\frac{2^3}{\sqrt{4}}\), \(\alpha_1=3\times10^{-6}\,\mathrm{m}\) and \(\ce{2H2 + O2 -> 2H2O}\). In JSON strings escape each backslash twice in source syntax. Lines beginning and ending with a pipe become table rows, e.g. `|Quantity|Unit|`. Cells are escaped plain text. Place only permitted PNG, JPG or WebP files under study/static/diagrams/ and enter just the filename. Static assets are accessible by URL. Never put confidential, identifying, restricted or reserved exam diagrams there.

KaTeX 0.16.47, auto-render, mhchem, fonts and license are vendored under study/static/katex. Rendering uses trust disabled and bounded macro expansion. Invalid expressions can display as literal text. Always inspect the preview. No AI or remote rendering service is used.
