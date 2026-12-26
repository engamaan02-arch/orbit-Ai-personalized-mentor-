"""Bounded and deliberately uncalibrated pilot rules."""

from django.core.exceptions import ValidationError


def defaults():
    return dict(
        successes=2,
        unsure_weight=1,
        skills=1,
        difficulties=1,
        recent_days=90,
        reopen=2,
        intervals=[3, 7, 14, 30],
        minimum_delay=1,
        exam_window=14,
        weights=dict(
            due=30,
            overdue=2,
            conflict=15,
            failure=12,
            pending=5,
            corrective=20,
            foundation=6,
            exam=10,
        ),
    )


def validate(r):
    d = defaults()

    def bounded(v, lo=1, hi=365):
        return type(v) is int and lo <= v <= hi

    if not isinstance(r, dict) or r.keys() != d.keys():
        raise ValidationError("Supply all and only the default rule keys.")
    days = r["intervals"]
    w = r["weights"]
    if not (
        isinstance(days, list)
        and 1 <= len(days) <= 12
        and all(bounded(x) for x in days)
        and days == sorted(set(days))
        and bounded(r["minimum_delay"], 1, days[0])
        and bounded(r["successes"], 2, 12)
        and bounded(r["unsure_weight"], 0, 2)
        and bounded(r["reopen"], 2, 10)
        and bounded(r["skills"], 1, r["successes"])
        and bounded(r["difficulties"], 1, min(3, r["successes"]))
        and bounded(r["recent_days"], days[-1], 3650)
        and bounded(r["exam_window"])
        and isinstance(w, dict)
        and w.keys() == d["weights"].keys()
        and all(bounded(x, 0, 100) for x in w.values())
    ):
        raise ValidationError(
            "Check interval order, evidence minimums, window and priority weights."
        )
