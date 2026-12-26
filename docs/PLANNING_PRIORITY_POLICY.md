# Planning priority policy

PlanningPolicy uses the newest saved version by primary key. The built-in planning-v1 is reserved. Authorized administrators with study.add_planningpolicy can publish a distinct version at /admin/study/planningpolicy/add/. Existing versions are read-only in admin. Snapshot rules and version stay with the accepted plan. Changes affect the next preview. Live launch checks the active version.

## Defaults and validation

|Rule|Default|Meaning|
|---|---:|---|
|buffer_percent|20|Reserve free time before subtracting today's estimates. Range 0–80|
|lesson_minutes, correction_minutes|15, 8|Whole minutes per study block, each 1–180|
|confirmed, suspected|20, 6|Extra priority for confirmed or repeated diagnostic difficulty and for suspected difficulty|
|preference|4|Multiply by preference count minus zero-based subject position|
|investigate|12|Additional priority for an unmet reviewed foundation|
|exam_focus, exam_days|5, 30|Extra priority for a ready review or issue within the student exam window of 1–365 days|
|backlog, carry_days|8, 14|One boost for previously scheduled eligible work within 0–90 days|
|stability|3|Keep prior daily choices when evidence is similar|
|balance|4|Discount concentration and enable alternating first opportunities for learning and revision|
|horizon_days|7|Preview 1–7 days|
|limits|1440 each|Independent daily ceilings of 0–1440 minutes for Learning, Correction, Revision and Assessment|

Priority weights are integers from 0 to 100. Unknown or missing fields, booleans and invalid bounds fail validation. No policy setting bypasses content gates.

## Ordering

Begin with [revision priority](REVISION_PRIORITY_MODEL.md), including pending, conflict, independent errors, due status, previous delayed results and reviewed foundations. Add the applicable planning adjustments above. A required lesson or optional guided step gets one additional point relative to its assessment. Deduct the floor of balance times the sum of minutes already allocated to this subject and category divided by the continuous session length. Internal ranks are ordering heuristics.

Among feasible candidates sort by earliest start, protected work first, then the balancing opportunity. When both categories are present and balance is enabled, prefer the first feasible learning and revision blocks in alternating order by local date ordinal parity. Then prefer higher adjusted rank, prior order, shorter duration and stable key. Tight constraints and protection can still displace tasks. No universal percentage split, score prediction or chapter weightage is used.
