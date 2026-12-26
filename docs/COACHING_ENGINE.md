# Coaching · Phase 4B

Orbit accepts student-entered course metadata, schedules and reports. There is no provider account connection. Use the isolated preview on 127.0.0.1 port 8005. The personal application on 8000 reached 0011. Start at /coaching/course/ and choose Add or import schedule on the saved course. Report a missed occurrence after its end. Scored tests retain their subjects until the result is corrected.

## Student workflow

1. Choose Demo or Reviewed. Independent is reserved for held-out assessments. Open /coaching/ and add a course. A provider is described on the enrollment, so two students need no shared directory. Choose Online, Offline, Recorded, Self-study or Custom. Set subject names, optional course dates, optional public HTTPS reference and whether to plan reported misses.
2. Add a class manually or [paste JSON](COACHING_SCHEDULE_IMPORT.md). Confirm the preview. Edit an occurrence by its stable ID. Cancel instead of deleting. Pause an enrollment to remove its demands from the next preview. Review enrollment dates before importing. Editing dates later does not rewrite existing occurrences.
3. Report attendance, progress, outcome or missed work. Partial effort means the portion of the estimate already covered. Completion closes a logistics requirement. Waivers require a reason. No tracking is inferred from opening a reference. No clock, video or attendance feed is connected.
4. Propose [concept coverage](COACHING_SYLLABUS_MAPPING.md). Open /planner/ to preview the combined roadmap and accept it. Return to coaching to see suggestions from the latest matching accepted plan. A stale plan needs another preview. /learning/ exposes independent evidence and due checks.
5. Use the existing quiz to verify learning. Reported activity does not modify grades, attempts, diagnostic snapshots, retention intervals or academic approvals. Independent results alone flow through the existing engine. Forecasts remain provisional.

## Coaching tests

Use a Test event with scheduled dates and comma-separated subjects. Report Completed or Attended. Optional score JSON uses whole nonnegative marks up to a positive maximum of 100000. When a subject breakdown is included, both totals must match and all test subjects must appear. Topic notes are short student statements. Negative and fractional schemes are unsupported.

```json
{"obtained":38,"maximum":100,"subjects":{"Physics":{"obtained":38,"maximum":100}},"topics":{"Motion":"Need another check"}}
```

Reports are unverified even when the timetable came from a file. No external score import, rank prediction or question extraction is implemented. Store metadata and brief personal notes only. Never enter credentials, private access links or copied question banks.

See [backlog and capacity](COACHING_BACKLOG.md), [local contract](COACHING_INTEGRATION_CONTRACT.md), [testing](TESTING.md) and [controlled upgrade](DEPLOYMENT.md).
