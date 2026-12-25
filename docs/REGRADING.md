# Correcting delivered content

1. Verify the original source and solution. If unresolved, dispute the version to stop new delivery. Open Questions → Review → Preview correction or invalidation.
2. Choose the new canonical A–D key, give the verified explanation and record a clear reason. Choose Invalidate if no reliable answer exists. The reason is visible to affected students. Keep private reviewer notes separate.
3. Preview the impact. Check the attempt IDs and previous and proposed outcomes. Open attempts block application. A staff-bound signed confirmation expires in 30 minutes. A changed version, response, form value or affected set requires a fresh preview.
4. Explicitly confirm. The operation runs atomically. A retry of the same correction returns the previous operation. A different replacement must be handled on the replacement version.
5. Review Corrections, Grade changes, the student result and the coverage dashboard. A corrected key produces a new version. Invalidation archives the unreliable item and excludes its responses from evidence. Corrections for older archived versions do not replace a newer published version.

Attempt.question remains the original delivered version. Its canonical answer, option_order, timestamps and revisions stay intact. Attempt.effective points to the corrected version when applicable. GradeChange stores before and after values, including issue states. The current projection updates correctness, independence and due date. Eligible successes use the original submission date and current review interval. Confidence and assistance rules still apply. Invalidated attempts retain exposure history.

A false miss is marked Withdrawn. Notes remain visible and the queue excludes its task. Later genuine linked misses can become independently actionable. Newly discovered errors open a corrective issue. Targeted retest and retention changes reconsider the latest valid check. Earlier legacy relationships with no explicit target cannot be safely reconstructed. The current application computes progress on read. It has no external mock regrading, rank predictor or separate weekly grade cache.
