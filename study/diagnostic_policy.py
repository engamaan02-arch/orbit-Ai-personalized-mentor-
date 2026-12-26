"""The defaults are also usable without a staff-created policy."""

from django.core.exceptions import ValidationError

SUBJECTS = ("Physics", "Chemistry", "Biology")
STAGES = ("Broad baseline", "Focused investigation", "Independent confirmation")
PURPOSES = ("Diagnostic", "Practice")


def defaults():
    return dict(
        questions=[3, 3, 3],
        minutes=[8, 8, 8],
        allocation={s: 1 for s in SUBJECTS},
        purposes=list(PURPOSES),
        probes=1,
        confirmation_errors=3,
        weights=dict(
            unseen=8,
            chapter=5,
            skill=2,
            difficulty=2,
            foundation=3,
            confident_miss=4,
            miss=10,
            uncertain=6,
            priority=1,
        ),
    )


def validate_rules(rules):
    def require(ok, detail):
        if not ok:
            raise ValidationError(detail)

    def number(x, lo, hi):
        return type(x) is int and lo <= x <= hi

    base = defaults()
    require(
        isinstance(rules, dict) and rules.keys() == base.keys(),
        "Use the full configuration schema.",
    )
    for key, maximum in [("minutes", 180), ("questions", 30)]:
        v = rules[key]
        require(
            isinstance(v, list)
            and len(v) == 3
            and all(number(x, 1, maximum) for x in v),
            f"Set three positive {key} budgets up to {maximum}.",
        )
    for key in ("allocation", "weights"):
        v = rules[key]
        require(
            isinstance(v, dict)
            and v.keys() == base[key].keys()
            and all(number(x, 0, 100) for x in v.values())
            and sum(v.values()),
            f"Check {key} names and integer values from 0 to 100.",
        )
    require(number(rules["probes"], 0, 5), "Allow zero to five prerequisite checks.")
    require(
        number(rules["confirmation_errors"], 2, 3),
        "Require two to three independent errors including confirmation.",
    )
    purposes = rules["purposes"]
    require(
        isinstance(purposes, list)
        and purposes
        and all(p in PURPOSES for p in purposes),
        "Use Diagnostic or Practice inventory.",
    )
