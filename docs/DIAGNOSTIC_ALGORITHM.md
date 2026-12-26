# Adaptive selection · adaptive-v1

The unit of selection is one fresh eligible question. The rule set prioritizes breadth first and seeks evidence for specific observations later. Scores are sorting weights, with no psychometric calibration.

## Eligibility

Default policy `pilot-1` permits only Demo. The newest immutable policy can authorize Reviewed. Sessions freeze the rule values, scope, weak self-report signal and grading interval. In Reviewed mode the default syllabus is the most recent published Official or Provisional version ordered by year then creation time. The internal begin service also accepts an explicit published version ID. A provisional source keeps its label.

- Demo requires Demo inventory and demo-v1 identities. Reviewed requires approved, dated, non-demo versions with an eligible verified source, matching syllabus ID, import, storage and redistribution permissions, and an active reviewed placement path. Both exclude reserved families. A reviewed required edge is mandatory for an authoritative probe.
- Only Diagnostic and Practice purposes are allowed, optionally narrowed by staff. Retests, guided practice, retention and exam reserves stay separate. Reject previously delivered family, code, normalized fingerprint and numerical stem shape across workspaces, even after cancellation or invalidation. This conservative heuristic may exclude unrelated items. Staff must still group semantic variants.
- No more than one item per concept per stage. Exclude disabled subjects and items whose estimated duration exceeds the remaining stage budget. Eligibility is checked on each selection and delivery. Revoked rights, readiness or mapping can end an open item without a grade.
- The server tracks active item time. Defaults are three questions and eight minutes per stage. Policy ranges are 1–30 questions, 1–180 minutes, integer subject allocations and weights from 0 to 100 with a positive total, zero to five probes and two or three errors for confirmation. Students can only lower time or count caps. The time limit controls admission. Already open questions may be completed.

## Ranking

Sum the active signals. History includes submitted valid non-guided attempts in the current workspace. “Latest” uses submission time then attempt ID. The selection event saves reason codes, weights via the session policy, score, rank, prior attempt IDs, scope, subject counts, remaining time and slots, eligible count and any probe rationale.

|Signal|Default weight|
|---|---:|
|Latest independent response incorrect|10|
|No prior independent evidence|8|
|Latest response excluded or reported as unsure or fairly confident|6|
|New subject and chapter pair|5|
|Latest independent miss very confident|4|
|Reviewed foundation at session start|3|
|New classified skill|2|
|New known difficulty|2|
|Self-reported low subject confidence|1|

1. **Baseline** uses the lowest ratio of subject items to allocation, then highest signal sum. Default allocation is one per subject. No overflow to a better stocked subject.
2. **Investigation** revisits sampled targets with errors or uncertainty. Direct foundations take precedence if the last two independent checks of a sampled target are wrong, the required edge is reviewed and the foundation has no independent evidence or its latest independent answer is wrong. Lower edge priority number wins before score. The default cap is one probe, maximum depth one. A probe cannot spawn its own investigation. One target receives at most one probe. Historical evidence can motivate this step but confirmation counts use this session alone.
3. **Confirmation** checks previously sampled concepts, prioritizing a recent miss or uncertainty, then score. A foundation check may itself receive a fresh confirmation. The stage can challenge an earlier conclusion.

Exact ties use shorter estimated time, code, version then primary key. Stable inputs yield the same selection. Display order is randomized once for shuffle-safe items and then stored. The selection log explains past decisions. Rebuilding an old candidate pool from a changed live bank is outside this version.

Stage stops include time or question caps, subject allocation reached, no further investigation indicated, all available targets checked, insufficient remaining time and no eligible inventory. Each stop records its stage and timestamp. Empty stages advance without forcing a response. Pause is a resumable state. Early finish, loss of eligibility or a coverage shortfall yields a partial report. A finished sample says nothing about whole-syllabus completeness.

## Active time · 3C.1

A visible quiz sends a CSRF-protected POST every 10 seconds and on reconnect or becoming visible. Delivery or resume starts one server clock per item. Under the SQLite immediate transaction, quiz refresh, save and heartbeat add the nonnegative server interval capped at 30 seconds and advance the same timestamp. Concurrent tabs share that timestamp. Pause, discard and submission settle the last interval and clear the clock. Heartbeats never change response revisions. No unload event is required.

Elapsed seconds retain fractions. The browser shows whole seconds and resynchronizes on successful contact. After closure or hiding, at most 30 seconds count beyond the last server contact unless another tab stays active. Long offline intervals can undercount and a visible idle tab counts. Pause explicitly for breaks. Historical settled durations remain intact.
