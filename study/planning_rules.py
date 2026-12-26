"""Weekly local-clock availability and immutable policy defaults."""

from datetime import time

from django.core.exceptions import ValidationError

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SUBJECTS = ("Physics", "Chemistry", "Biology")
GROUPS = ("Revision", "Learning", "Correction", "Assessment")


def defaults():
    return dict(
        buffer_percent=20,
        lesson_minutes=15,
        correction_minutes=8,
        confirmed=20,
        suspected=6,
        preference=4,
        backlog=8,
        investigate=12,
        balance=4,
        stability=3,
        exam_focus=5,
        exam_days=30,
        horizon_days=7,
        carry_days=14,
        limits={group: 1440 for group in GROUPS},
    )


def validate_rules(rules):
    bounds = dict(
        buffer_percent=(0, 80),
        lesson_minutes=(1, 180),
        correction_minutes=(1, 180),
        confirmed=(0, 100),
        suspected=(0, 100),
        preference=(0, 100),
        backlog=(0, 100),
        investigate=(0, 100),
        balance=(0, 100),
        stability=(0, 100),
        exam_focus=(0, 100),
        exam_days=(1, 365),
        horizon_days=(1, 7),
        carry_days=(0, 90),
    )

    def within(x, lo, hi):
        return type(x) is int and lo <= x <= hi

    if (
        not isinstance(rules, dict)
        or rules.keys() != defaults().keys()
        or any(not within(rules[k], *v) for k, v in bounds.items())
    ):
        raise ValidationError(
            "Use the specified integer policy fields and valid bounds."
        )
    limits = rules["limits"]
    if (
        not isinstance(limits, dict)
        or set(limits) != set(GROUPS)
        or any(not within(n, 0, 1440) for n in limits.values())
    ):
        raise ValidationError(
            "Set daily minutes from 0 to 1440 for each workload category."
        )


def periods(value):
    """Parse lines like Mon,Wed 09:00-12:00 or * 18:00-20:00."""
    result = [[] for _ in DAYS]

    def minute(s):
        if s == "24:00":
            return 1440
        parsed = time.fromisoformat(s)
        if parsed.strftime("%H:%M") != s:
            raise ValueError
        return parsed.hour * 60 + parsed.minute

    try:
        for line in value.splitlines():
            if not line.strip():
                continue
            days, span = line.split()
            start, end = map(minute, span.split("-"))
            if start >= end:
                raise ValueError
            for day in DAYS if days == "*" else days.split(","):
                result[DAYS.index(day)].append((start, end))
    except (ValueError, TypeError):
        raise ValidationError(
            "Use one range per line, e.g. Mon,Wed 09:00-12:00 or * 18:00-20:00."
        ) from None
    for day, ranges in enumerate(result):
        combined = []
        for a, b in sorted(ranges):
            if combined and a <= combined[-1][1]:
                combined[-1] = (combined[-1][0], max(b, combined[-1][1]))
            else:
                combined.append((a, b))
        result[day] = combined
    return result
