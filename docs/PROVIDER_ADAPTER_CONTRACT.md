# Provider adapter boundary

The only implemented adapter is local manual or pasted JSON input through study.coaching.parse, preview and confirm. External access is absent. Student reports are never provider attestations.

A future adapter should advertise a versioned capability set covering authorized course metadata, schedules, progression, completion and test metadata separately. Treat absent capabilities as unavailable. Require explicit student authorization and provider permission for each scope. Keep token exchange outside the planner and never put credentials, cookies or private URLs into these records.

Normalize permitted metadata to owner, workspace, enrollment, provider occurrence ID, source revision, provenance, aware times and status. Resolve provider aliases before generating local keys. Preserve source revisions and cancellations. Reuse bounded validation, preview diffs and atomic confirmation. Repeated revisions must not duplicate work. A failed batch should leave the last accepted state available with a visible error and retry path. Never infer deletion from missing pages or failure.

On revocation, stop reads, disable pending sync, invalidate ephemeral access and respect applicable retention and deletion requirements. Keep independently established Orbit evidence separate. Provider verification would require an authenticated source and provenance model beyond the local student reports. No private endpoint discovery, scraping, playback control, copyrighted content copying or external service is implemented.
