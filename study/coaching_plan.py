"""Project local coaching onto the existing planner. No assessment creation."""

from collections import defaultdict
from datetime import timedelta

from django.utils import timezone

from .coaching import TERMINAL, records


def minute(t):
    return t.hour * 60 + t.minute


def project(user, mode, at, nights, pref, tasks, source, *, buffer_percent=20):
    fixed = defaultdict(list)
    suggestions = {}
    seen = set()
    until = at.date() + timedelta(days=nights)
    selected = {
        t["code"]: t
        for t in tasks
        if t["required"] in {"Practice", "Diagnostic", "Retention", "Retest"}
    }
    activities = records(user, mode).filter(cancelled=False, start__date__lt=until)

    # Prefer completed or most advanced shared work regardless of import order.
    def progress(a):
        return (
            a.progress in TERMINAL,
            a.done,
            a.progress == "Missed" and a.enrollment.catch_up,
        )

    for a in sorted(activities, key=progress, reverse=True):
        start, end = timezone.localtime(a.start), timezone.localtime(a.end)
        missed = a.progress in {"Missed", "Partial", "In progress"} and end <= at
        identity = (
            a.enrollment.provider.casefold(),
            a.kind,
            a.title.casefold(),
            tuple(sorted(v.strip().casefold() for v in a.subject.split(","))),
            start,
            end,
        )
        if (
            identity not in seen
            and a.kind != "Homework"
            and not missed
            and not a.caught_up
        ):
            day = max(start.date(), at.date())
            while day <= end.date() and day < until:
                x = minute(start) if day == start.date() else 0
                y = minute(end) if day == end.date() else 1440
                if x < y:
                    fixed[day].append(
                        dict(title=a.title, kind=a.kind, start=x, end=y, id=a.pk)
                    )
                day += timedelta(days=1)
        messages = []
        for code in a.mapping:
            s = source["states"].get(code)
            if (
                not s
                or not s["mapped"]
                or mode != "Demo"
                and (not a.reviewed or str(s["syllabus"]) != a.syllabus)
            ):
                messages.append(f"{code} · provisional or outdated mapping")
                continue
            t = selected.get(code)
            if s["sufficient"]:
                messages.append(
                    f"{code} · independent evidence sufficient. Consider waiving redundant catch-up."
                )
            elif not t or t["blocks"]:
                messages.append(
                    f"{code} · "
                    + (
                        " / ".join(t["blocks"])
                        if t
                        else "No eligible independent question"
                    )
                )
            elif a.progress in {"Completed", "Attended"}:
                messages.append(f"{code} · {t['kind']} via Orbit")
                if "coaching verification" not in t["reasons"]:
                    t["reasons"] = t["reasons"] + ["coaching verification"]
                    t["priority"] += 5
                    t["explanation"] += (
                        " Check understanding independently after reported coaching."
                    )
            else:
                messages.append(f"{code} · {s['state']}")
            if t and t["deps"]:
                messages.append(
                    "Investigate foundations first: " + ", ".join(t["deps"])
                )
        if a.result:
            messages.append("Reported score only. Consider an independent diagnostic.")
        suggestions[str(a.pk)] = messages
        if identity in seen:
            messages.append("Duplicate commitment counted once.")
            continue
        seen.add(identity)
        if a.progress in TERMINAL or not (
            a.kind == "Homework" or missed and a.enrollment.catch_up
        ):
            continue
        homework = a.kind == "Homework"
        overdue = homework and end <= at
        reason = (
            ("Overdue homework" if overdue else "Homework deadline")
            if homework
            else "Reported incomplete class"
        )
        explanation = f"{reason} · {end:%d %b %H:%M}. Self-reported effort only."
        previous = None
        # Split only flexible work. Each offset is a stable requirement.
        typical = user.profile.minutes * (100 - buffer_percent) // 100
        step = min(45, pref.session_minutes, typical or 45)
        # Limit generated blocks per activity, keeping the remainder visible.
        for index, offset in enumerate(range(a.done, a.minutes, step)):
            overflow = index >= 64
            key = f"coaching/{a.pk}/{a.cycle}/{offset}"
            tasks.append(
                dict(
                    key=key,
                    code=f"coaching-{a.pk}",
                    name=a.title,
                    subject=a.subject,
                    kind="Homework" if homework else "Catch-up",
                    group="Learning",
                    minutes=a.minutes - offset
                    if overflow
                    else min(step, a.minutes - offset),
                    priority=36
                    if overdue
                    else 25
                    if homework and end - at <= timedelta(days=1)
                    else 12,
                    reasons=[reason],
                    explanation=explanation,
                    blocks=["Additional work beyond 64 blocks. Replan after studying."]
                    if overflow
                    else [],
                    deps=[],
                    due=start.isoformat() if homework else None,
                    deadline=end.isoformat() if homework else None,
                    item=None,
                    issue=None,
                    evidence=[],
                    state=a.progress,
                    correct=None,
                    criteria="Report study effort. Academic evidence requires an Orbit assessment.",
                    required="External study",
                    resource=a.reference,
                    requires=previous,
                    availability="Blocked" if overflow else "Eligible",
                    lifecycle="Deferred",
                    coaching=a.pk,
                    offset=offset,
                    revision=a.revision,
                )
            )
            if overflow:
                break
            previous = key
    return fixed, suggestions


def reserve(events, windows, commitments):
    """Union overlapping fixed spans and surface unsatisfied constraints."""
    merged = []
    conflicts = []
    for row in sorted(events, key=lambda r: r["start"]):
        start, end = row["start"], row["end"]
        if not any(a <= start and end <= b for a, b in windows):
            conflicts.append(row["title"] + " outside study windows")
        if any(start < b and end > a for a, b in commitments):
            conflicts.append(row["title"] + " overlaps a personal commitment")
        if merged and start < merged[-1][1]:
            conflicts.append(row["title"] + " overlaps another coaching event")
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged, sum(b - a for a, b in merged), conflicts
