# Revision priority

Rank eligible work independently of the daily time budget. The score is a scheduling heuristic. It estimates attention needed and cannot measure forgetting or predict marks.

|Signal|Default added points|
|---|---:|
|Due|30|
|Each whole overdue day, capped at 30 days|2|
|Conflicting evidence|15|
|Each failed delayed review, up to three|12|
|Retention unverified|5|
|Latest independent run includes unresolved misses|20|
|Foundation in a reviewed Required edge with reviewed endpoints|6|
|Within 14 days of a configured future deadline|10|

Weights are integers from zero to 100. High starts at 40, Normal at 15, otherwise Low. Resolve ties by shorter estimated question duration then stable ID. Upcoming tasks sort by due time first. Estimates exclude time spent studying.

A corrective issue takes priority over a delayed check. If evidence is sparse before a deadline, a fresh Practice item can supply another observation. Otherwise use a due Retention item, or fresh Practice or Diagnostic inventory to collect initial evidence. The queue emits one decision per concept. Block missing content, unavailable mapping, reserved assessments, unsigned academic delivery, open assessment conflicts and paused diagnostic targets. Show permitted resource presence separately. Absence of a video does not prevent a student completing a correction from their notebook.
