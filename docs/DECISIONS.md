# Pilot decisions
- Follow the review's Django recommendation. Use one database and one app while domains are small.
- Keep one question per check. One distinct family contributes at most once per student. Count independent answers directly. Exclude guesses, unknowns and skips. Assistance is self-managed. No probability of mastery.
- Default revision delay is three local calendar days, doubled after a passed delayed check. REVIEW_DAYS configures the initial delay. These are heuristics.
- Use the student's free minutes after commitments, reserve 20%, estimate two minutes for checks and five for correction plus retest. Today’s override is stored per learner and local date.
- Manual completed mocks use additive totals when all three scores are provided. Partial results and negative marks are permitted. These checks do not establish official scoring rules.
