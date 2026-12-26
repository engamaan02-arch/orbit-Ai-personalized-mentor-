# Coaching schedule import

Open a course's Add or import schedule page. Use the manual editor in India time or paste an array following [the example](../examples/coaching.json). Only submit metadata you may use. No URLs are fetched.

|Field|Rule|
|---|---|
|external|Stable slug unique within the enrollment. At most 90 characters including generated suffixes|
|kind|Live, Recorded, Doubt, Test or Homework|
|title, subject|Required. Separate multiple enrolled subjects by commas|
|start, end|ISO datetimes with offset, minute precision. Homework uses release and deadline. Other events occupy their fixed interval|
|minutes|Whole estimated minutes 1–1440. Fixed busy time uses the actual span|
|chapter, reference|Optional topic label and permitted public HTTPS link without user info, query or fragment|
|weeks|Optional 1–12 weekly occurrences, including the first|
|cancelled|Optional boolean. Supply a full replacement record with the same ID to cancel|

Maximum 100000 characters, 100 input rows and 240 expanded events. Fixed spans are positive and at most 24 hours. Homework spans can extend to 366 days. Recurrences use seven elapsed days from the supplied UTC offset. Handle daylight-saving exceptions by editing individual occurrences. The first ID remains unchanged, later IDs append -w2, -w3 etc. Duplicate IDs in a file, unknown fields, missing offsets, invalid amounts and unsupported subjects are errors.

Preview lists create, update and unchanged rows, old values, new UTC times and overlaps. Recorded conflicts require student judgment. The 15-minute signed digest binds the owner, course revision, event edits and proposed changes. Edited or stale submissions require a fresh preview. Confirmation revalidates inside an atomic transaction. Reimporting unchanged content adds an import log but no extra activities. Omitted IDs stay intact, including later occurrences when a series is shortened. Cancel unwanted dates explicitly. Avoid changing the meaning of an existing ID.

The student can review the 30 latest log entries. Earlier history remains in the owner export. Test marks, topic links and progress have separate workflows.
