# Local SQLite schema through study 0004
User owns a Profile, external Mock entries, Attempts and DailyAvailability. Concept has a stable code, subject, chapter, name, scope version and exercise. Question references Concept and carries family, version, purpose, validation state, source, options, zero-based key and explanation. Delivered rows are protected from ordinary edits.

Attempt stores timestamps, canonical answer, confidence, revision, nullable correctness, independent flag, estimator and due date. Unique user/family and one unfinished attempt per user. Mistake holds one origin, editable cause, note and status.

- 0002 stores the original issue fields in legacy JSON and retains old retest and retention links. New attempts reference one target issue. Order checks by started time and ID. Attempt outcomes preserve wrong answers, skips and uncertain successes. A linked wrong answer has its own Mistake with recurrence_of pointing to the actionable issue. Splitting the miss leaves the original attempt target intact.
- 0003 stores option_order as displayed position to canonical index. Existing attempts use identity. Question.shuffle_safe defaults to false. Only matched demo stem and option sets are enabled during upgrade.
- 0004 stores one minutes override per user and local date, including zero. Reset removes that date's override. Old session-only values are not imported.

Data export includes attempts, option orders, targets, legacy and recurrence links, ordered check history, mocks, profile and availability. It omits question keys. A complete historical regrade ledger remains future work.

## Phase 3A · study 0005_content
- AcademicSource owns provenance, edition and rights. Question.reference is the source FK and Question.source is the specific citation. Existing demo questions link to orbit-demo. Legacy non-demo items with absent provenance cannot enter the eligible pool automatically.
- Question retains its primary key. Stable code with version replaces unique stem so corrected wording can be identical. Backfill assigns legacy-<pk> IDs and computes normalized fingerprints. Additional fields store purpose, reservation, secondary concepts, difficulty, skill, format, timing, language, review details, authoring, diagram, notation, topic and syllabus. ImportBatch stores the committed digest and validation report. ReviewEvent is the staff decision log.
- Attempt adds workspace (existing attempts default to Demo), effective version and invalid flag. Correction preserves original and replacement version IDs. GradeChange is unique per operation and attempt. It records before/after projections without changing the original delivered key or answer. Student account deletion cascades to its per-attempt changes.
- Existing profiles, external results, answer permutations, issue links and availability survive the upgrade. The data migration is forward-only. Restore the matching backup and code together for rollback.

## Phase 3B · study 0006_knowledge_graph

SyllabusVersion uses a stable slug PK, exam and exam year, document metadata, review dates, reviewer, state and optional import digest/operator. SyllabusNode holds a version-scoped slug, source locator, parent FK, level, subject, class and branch, optional resource, review and activity state. Only leaf placements link the existing Concept PK. One stable ID may have multiple placements. Dependency holds version and directed Concept FKs, typed uniqueness, a self-link check, priority, rationale and review. New models have creation/update timestamps. Indexes cover version/level/subject and version/kind/review. Question.prerequisites adds a join table alongside secondary. Existing attempt, question and grade rows require no backfill. SyllabusVersion source metadata describes the syllabus document. AcademicSource continues to control question rights.

## study.0007_diagnostics

- Profile gains optional exam year, three confidence choices, studied chapters, coaching status and priorities. Previous scores and experience use the existing background field. Mock remains separate. Attempt confidence adds Unsure.
- DiagnosticPolicy has a unique version, validated rule JSON, academic gate and creation time. Staff add new versions. A built-in disabled policy works on empty databases.
- DiagnosticSession belongs to a user and optionally protects a SyllabusVersion. One unfinished program per user is enforced by a conditional unique constraint. Workspace and start time are indexed with the user. It stores effective settings, reviewed scope, state, stage, timestamps, revision, stops, close-time report and stale flag.
- DiagnosticItem is unique by session and position and one-to-one with Attempt. It stores the stage, reason codes, mapping context, original response snapshot, clock, elapsed seconds and observed answer changes. The delivered question, display order, current grade, issue and correction audit remain on existing relations. Owner deletion cascades through session and item data.
- There is no import, approval, data backfill or reseed operation in 0007. See the [controlled upgrade](DEPLOYMENT.md).

## study.0008 and study.0009

0008 parks paused diagnostic attempts while preserving one unparked active attempt per owner and global user/family uniqueness.

0009_learning_history adds Attempt.learning_context with an empty dictionary for legacy rows, correction acknowledgement and optional revision policy and due time. MasteryPolicy stores unique version, validated JSON rules, optional aware horizon and creation time. LearningEvent references its attempt with cascade deletion, event key, applied policy name, before and after JSON and recorded timestamp. The unique attempt/event pair prevents duplicate outcomes. Owner filtering uses attempt.user. The existing question, concept, family and foreign key indexes support evidence joins. Export includes learning events. No backfill of invented transitions.

## 0010_adaptive_planner · isolated acceptance

Four additive tables with no personal data migration, seed operation or alterations to historical tables.

|Model|Scope and integrity|
|---|---|
|PlanningPreferences|One per user. Exam label, optional exam and syllabus dates, weekend override, weekly windows, commitments, rest days, subject order and break settings. Reuses Profile and DailyAvailability|
|PlanningPolicy|Unique version and validated JSON rules. Newest published primary key applies. Reserved built-in planning-v1|
|StudyPlan|Unique index on user, workspace, local day and generation. Created time, reason, policy, inputs, preserved outcomes, forecast and decision snapshot|
|PlannedWork|Unique index on user, workspace and requirement key. Lock, activity status, reported minutes, event trail, change timestamp and nullable unique Attempt link|

User-owned records follow existing account deletion and personal export scope. The planner references canonical attempts and evidence IDs. It stores no question answer key. A graded outcome remains on the linked Attempt. The migration adds four content types and 16 standard permissions on a normally initialized installation. The [controlled upgrade](DEPLOYMENT.md) passed for personal SQLite in Phase 4A.1.

## 0011_coaching · isolated only

- Enrollment belongs to a user, unique by user, workspace, provider and batch. Includes category, subject list, date bounds, reference, active flag, catch-up preference and revision.
- CoachingActivity is unique by enrollment and external occurrence ID with an enrollment/start index. Stores aware start and end, estimate, source, revision, cancellation, progress, effort offset, cycle, self-reported score context and versioned mapping metadata. The review_coaching_mapping permission is separate.
- CoachingLog records actor, enrollment, timestamp, action and JSON details indexed by enrollment and descending creation. Schedule changes preserve previous and new metadata. Student account deletion cascades through enrollments. Actor deletion on unrelated reviews clears the actor reference.

Three new tables only. No alterations to legacy models, no data population. Owner export includes all three datasets.

## Phase 4C · unchanged logical schema

No migration file or model change. An empty PostgreSQL 17.12 lab applied 29 migrations including all 11 study migrations through 0011_coaching. PostgreSQL public schema inspection returned 39 tables, 39 primary keys, 51 foreign keys, 34 checks, 33 unique constraints and 166 indexes including framework objects. All reported constraints were validated and indexes valid. The two partial unique indexes for single_active and single_diagnostic were verified separately. Hosted objects belong in a private schema. Raw SQLite and PostgreSQL index counts need not match.

IDs include string keys as well as numeric sequences. Test transfer preserves these and checks sequence advancement, ordered option arrays, JSON objects, datetime precision, grade changes and links. PostgreSQL stores JSONField as jsonb. Never depend on object key order. There are no current study DecimalFields. Integer marks and minutes remain integers. No extension, document, embedding or AI usage schema was added.

## 4C.1 managed development comparison

The orbit namespace has the same 29 migration entries, 39 tables, 354 columns, 157 constraints, 166 indexes and 35 sequences as the empty local PostgreSQL baseline. The 157 constraints include 39 primary keys, 51 foreign keys, 34 checks and 33 unique constraints. No new application migration was added. Synthetic application rows were checked separately from database metadata.

## Phase 5A · intelligence.0001_foundation

Six additive models depend on study.0011_coaching and the Django auth user. Document links an uploader, source, concept and optional syllabus placement. Source/code/version is unique with one current edition per source/code. Decision preserves reviewer attribution. Chunk preserves document order and passage digest. Embedding stores exact model identity, width, digest and JSON vector with uniqueness per chunk/model. Gate serializes quota changes. Usage stores scoped request metadata without prompt bodies. No extension DDL or data migration. Both persistent databases reached this schema during Phase 5A.1.
