# Local SQLite schema through study 0004
User owns a Profile, external Mock entries, Attempts and DailyAvailability. Concept has a stable code, subject, chapter, name, scope version and exercise. Question references Concept and carries family, version, purpose, validation state, source, options, zero-based key and explanation. Delivered rows are protected from ordinary edits.

Attempt stores timestamps, canonical answer, confidence, revision, nullable correctness, independent flag, estimator and due date. Unique user/family and one unfinished attempt per user. Mistake holds one origin, editable cause, note and status.

- 0002 stores the original issue fields in legacy JSON and retains old retest and retention links. New attempts reference one target issue. Order checks by started time and ID. Attempt outcomes preserve wrong answers, skips and uncertain successes. A linked wrong answer has its own Mistake with recurrence_of pointing to the actionable issue. Splitting the miss leaves the original attempt target intact.
- 0003 stores option_order as displayed position to canonical index. Existing attempts use identity. Question.shuffle_safe defaults to false. Only matched demo stem and option sets are enabled during upgrade.
- 0004 stores one minutes override per user and local date, including zero. Reset removes that date's override. Old session-only values are not imported.

Data export includes attempts, option orders, targets, legacy and recurrence links, ordered check history, mocks, profile and availability. It omits question keys. A complete historical regrade ledger remains future work.
