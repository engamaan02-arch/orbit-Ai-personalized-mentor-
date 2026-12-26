# Evidence policy · evidence-v1

The newest MasteryPolicy row is active. Creating a version in /admin/study/masterypolicy/ requires staff access and study.add_masterypolicy. Versions are append-only through the application. Copy the current rules into a new named version to adjust them or restore prior settings. The built-in name is reserved. Current results replay all eligible records with the new policy. Historical decisions retain their version.

## Eligibility

- Follow Attempt.question and effective corrected version, submission time then ID. Restrict by owner, workspace and concept. Exclude invalid and unfinished records and hide open diagnostic results. One family can contribute once. The database also protects user/family uniqueness across workspaces.
- Demo uses demo-v1 concepts and Demo inventory. Reviewed evidence requires a published map with fully reviewed ancestry, matching syllabus, approved dated version, verified non-demo source and import, storage and redistribution permissions. Independent exam reserves stay in their own workspace. Review delivery still requires academic sign-off. No cross-concept credit.
- Baseline and adaptive stages come from DiagnosticItem. Otherwise use purpose including Guided, Practice, Retest, Retention, Sectional, Mock or Simulation. Practice or Sectional with topic Chapter or Mixed preserves that context. Full exams and resource completion ingestion are outside the pilot. A logged mock total, preference, declared confidence, resource view or study time adds no independent attempts.
- Each event includes original and effective question identity, mapping, family, purpose, correctness, confidence, assistance, skill, difficulty, timing and eligibility. The pilot has no hint delivery and no second exposure of a family. Previous exposure is controlled at delivery. A self-confirmed correction is recorded on retest start and contributes no credit by itself.

## Sufficiency

A fresh independent success earns two internal evidence units. Unsure earns one by default, configurable from zero to two. Wrong independent answers reset the positive streak. Guesses, unknowns, guided or skipped checks contribute no units. Two full successes in 90 days are required by default. The threshold can be 2–12 success equivalents. Skill and difficulty thresholds of one disable additional diversity gates. Higher values require that many distinct classified skills and known difficulties in the positive window. Unknown metadata cannot satisfy an enabled diversity gate.

No events means Unassessed. Only excluded responses mean Insufficient evidence. Independent misses alone mean Learning. A positive streak below threshold means Developing. A sufficient streak means Independently demonstrated. Mixed support with a recent error and insufficient recovery triggers Conflicting evidence. Two consecutive independent errors after previously meeting the threshold give Weakness reopened, configurable from two to ten. The earlier resolution stays in history. The corrective notebook can request work after one error. This is distinct from the stronger reopening claim. Use only reviewed Required links for prerequisite investigation. No credit propagates through the graph.

These are pilot decisions. Units are neither marks nor calibrated probabilities. Ageing can remove current sufficiency without creating a failure.
