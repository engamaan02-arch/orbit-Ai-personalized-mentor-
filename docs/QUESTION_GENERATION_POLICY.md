# Question Generation Policy (`qgen-v1`)

## Authorized strategies (9)

`foundational`, `conceptual`, `application`, `numerical`, `misconception`, `prerequisite_probe`, `corrective`, `retest`, `retention`.

## Bounds & safety controls

- **Staff-only:** Requires `intelligence.add_generationrequest`. Non-staff requests raise `PermissionDenied` (HTTP 403).
- **Batch cap:** `1–5` candidates per request (`MAX_BATCH_SIZE = 5`).
- **Idempotency:** Unique `request_id` prevents duplicate requests/batches on retries.
- **Provider & spend ceiling:** Offline deterministic generator only (`ORBIT_AI_MODE=off` on persistent targets, **₹0 spend**). External `GROQ`/`GEMINI` profiles remain `DataClass.SYNTHETIC` only.
- **Quota control:** Every generation reserves capacity through `intelligence.gateway.dispatch(..., purpose="candidate")`. Exhausted quotas mark `state="Blocked"`, `error_code="quota"`.
- **RAG grounding:** Requires live permitted evidence in `intelligence.documents.scope_docs(workspace)`. Missing evidence marks `state="Insufficient"` (zero fabricated candidates).
- **No direct approval:** `QuestionCandidate` can transition only to `Pending`, `Revision requested`, `Rejected`, `Eligible for import`, or `Imported pending` (via `study.imports.commit()` creating `Question.state="Pending"`).
- **Reviewer separation:** For `Reviewed` candidates, the generating staff user (`request.owner`) cannot mark their own candidate `Eligible for import`.
- **Uncalibrated difficulty:** `difficulty_calibrated` is permanently `False` for generated drafts. Heuristic estimates never fabricate IRT parameters.
