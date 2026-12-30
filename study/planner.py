"""Daily and rolling plans from one owner-scoped revision snapshot."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from math import ceil

from django.core.exceptions import ValidationError
from django.db.models import Max, Sum
from django.forms.models import model_to_dict
from django.utils import timezone

from . import mastery, revision
from .coaching_plan import project, reserve
from .diagnostic_report import current
from .graph import Graph
from .models import (
    Concept,
    PlannedWork,
    PlanningPolicy,
    PlanningPreferences,
    Question,
    StudyPlan,
)
from .planning_rules import DAYS, periods


def clock_label(n):
    return f"{n // 60:02}:{n % 60:02}"


def study_blocks(rows, *, max_task_minutes=10):
    """Group contiguous short same-subject/group tasks into readable focus blocks.

    Preserves all underlying PlannedWork rows & exact timing invariants untouched.
    """
    blocks = []
    for row in rows or ():
        if row.get("break"):
            continue
        mins = int(row.get("minutes") or 0)
        subj = row.get("subject") or "General"
        grp = row.get("group") or "Study"
        if (
            blocks
            and mins <= max_task_minutes
            and blocks[-1]["short_block"]
            and blocks[-1]["subject"] == subj
            and blocks[-1]["group"] == grp
        ):
            blocks[-1]["end"] = row["end"]
            blocks[-1]["minutes"] += mins
            blocks[-1]["count"] += 1
        else:
            blocks.append(
                {
                    "subject": subj,
                    "group": grp,
                    "start": row["start"],
                    "end": row["end"],
                    "minutes": mins,
                    "count": 1,
                    "short_block": mins <= max_task_minutes,
                }
            )
    return blocks


def availability(
    day, pref, minutes, override, rules, windows, commitments, start=0, spent=0, fixed=0
):
    weekday = day.weekday()
    rest = DAYS[weekday] in {x.strip() for x in pref.rest_days.split(",")}
    base = (
        pref.weekend_minutes
        if weekday >= 5 and pref.weekend_minutes is not None
        else minutes
    )
    base = 0 if rest else base
    if override is not None:
        base = override
    slots = [(max(a, start), b) for a, b in windows[weekday] if b > start]
    for c, d in commitments[weekday]:
        slots = [
            piece
            for a, b in slots
            for piece in ((a, min(c, b)), (max(d, a), b))
            if piece[0] < piece[1]
        ]
    if pref.exam_date and day > pref.exam_date:
        base = 0
    return min(
        max(0, (base - fixed) * (100 - rules["buffer_percent"]) // 100 - spent),
        sum(b - a for a, b in slots),
    ), slots


def status(work, day=None):
    if day and work.status == "Deferred" and timezone.localdate(work.changed) < day:
        return "Planned"
    if work.attempt_id:
        a = work.attempt
        return (
            "Invalidated"
            if a.invalid
            else "In progress"
            if not a.submitted
            else "Skipped"
            if a.answer is None
            else "Submitted"
        )
    return work.status


def candidates(user, mode, at, rules, pref):
    source = revision.plan(user, mode, at=at)
    states = source["states"]
    subjects = dict(Concept.objects.values_list("pk", "subject"))
    questions = {
        q.pk: q
        for q in Question.objects.filter(
            pk__in=[s["question_id"] for s in states.values() if s["question_id"]]
        ).only("pk", "purpose", "topic")
    }
    version, mapping = mastery.catalog(mode)
    graph = Graph()
    graph_error = ""
    if version and mode == "Reviewed":
        try:
            graph = Graph(
                version.edges.filter(review="Reviewed", kind="Required").values_list(
                    "source_id", "target_id"
                )
            )
            graph.order()
        except ValidationError as exc:
            graph_error = exc.messages[0]
    findings = (
        {}
        if user.diagnostics.filter(ended=None).exists()
        else current(user, mode, version).get("findings", {})
    )
    inventory = defaultdict(set)
    if mode != "Demo":
        for (
            code,
            purpose,
            state,
            allowed,
            verified,
            stored,
            imported,
            checked,
            demo,
        ) in Question.objects.values_list(
            "concept_id",
            "purpose",
            "state",
            "reference__can_redistribute",
            "reference__verified",
            "reference__can_store",
            "reference__can_import",
            "reference__checked",
            "demo",
        ):
            label = (
                "Demo only"
                if demo
                else "Pending review"
                if state in ("Draft", "Pending")
                else "Withdrawn version"
                if state in ("Archived", "Disputed", "Rejected")
                else "Permission restricted"
                if not all((allowed, verified, stored, imported, checked))
                else "Unavailable or exposed"
            )
            inventory[code, purpose].add(label)
    links = {}
    if version:
        links = dict(
            version.nodes.filter(review="Reviewed", active=True, concept_id__in=mapping)
            .exclude(resource="")
            .values_list("concept_id", "resource")
        )
    assisted = set(
        user.attempt_set.filter(
            workspace=mode, question__purpose="Guided", invalid=False
        ).values_list("target_id", flat=True)
    )
    guided = {}
    for q in (
        mastery.eligible(mode, version, mapping, user)
        .filter(purpose="Guided")
        .order_by("seconds", "pk")
    ):
        guided.setdefault(q.concept_id, q)
    tasks = []
    for code, s in states.items():
        purpose = s["required"]
        issue = s["issue_id"]
        subject = subjects[code]
        reasons = list(s["reason_codes"])
        notes = [s["explanation"]]
        rank = s["priority"]
        finding = findings.get(code, {}).get("state")
        if finding in (
            "Confirmed difficulty",
            "Repeated difficulty",
            "Suspected weakness",
        ):
            rank += rules[
                "confirmed"
                if finding in ("Confirmed difficulty", "Repeated difficulty")
                else "suspected"
            ]
            reasons.append(finding)
            notes.append(f"Diagnostic finding: {finding}.")
        preferences = [v.strip() for v in pref.subject_order.split(",")]
        if (
            pref.exam_date
            and 0 <= (pref.exam_date - at.date()).days <= rules["exam_days"]
            and (issue or s["ready"])
        ):
            rank += rules["exam_focus"]
            reasons.append("exam focus")
            notes.append("Review or correction near your target exam.")
        if subject in preferences:
            rank += rules["preference"] * (
                len(preferences) - preferences.index(subject)
            )
            reasons.append("subject preference")
        due = (
            timezone.localtime(s["due"])
            if s["due"] and purpose == "Retention"
            else None
        )
        blocks = list(s["blocks"])
        if not s["available"]:
            blocks.extend(sorted(inventory[code, purpose]))
        if graph_error:
            blocks.append(graph_error)
        deps = [
            k
            for k in graph.direct(code)
            if k not in mapping
            or k not in states
            or not states[k]["sufficient"]
            or states[k]["reopened"]
        ]
        if set(deps) - set(mapping):
            blocks.append("Missing reviewed prerequisite placement")
        if deps:
            blocks.append("Check required foundation first: " + ", ".join(deps))
        if due:
            notes.append(
                "A delayed check is eligible from " + due.isoformat(timespec="minutes")
            )
        key = f"{code}/{purpose}/{issue or 0}/{s['question_id'] or 0}"
        q = questions.get(s["question_id"])
        label = (
            q.topic + " assessment"
            if q and q.topic in ("Mixed", "Chapter")
            else purpose
        )
        category = (
            "Revision"
            if purpose == "Retention"
            else "Correction"
            if purpose == "Retest"
            else "Assessment"
        )
        task = dict(
            key=key,
            code=code,
            name=s["name"],
            subject=subject,
            kind=label,
            group=category,
            minutes=ceil(s["seconds"] / 60) if s["seconds"] else None,
            priority=rank,
            reasons=reasons,
            explanation=" ".join(notes),
            blocks=blocks,
            deps=deps,
            due=due.isoformat() if due else None,
            item=s["question_id"],
            issue=issue,
            evidence=s["supporting"],
            state=s["state"],
            correct=s["correct"],
            criteria="Submit a fresh eligible assessment.",
            required=purpose,
            resource="",
            requires=None,
        )
        tasks.append(task)
        if not s["independent"] and code not in links and mode == "Reviewed":
            tasks.append(
                task
                | dict(
                    key=f"{code}/study/missing",
                    group="Learning",
                    kind="New concept learning",
                    required="Reviewed resource",
                    item=None,
                    minutes=rules["lesson_minutes"],
                    criteria="Record completion of study activity.",
                    blocks=["No reviewed learning link on this placement"]
                    + [b for b in blocks if not b.startswith("No fresh eligible")],
                    explanation="A reviewed resource is needed for linked learning.",
                )
            )
        if issue and purpose == "Retest" or not s["independent"] and code in links:
            corrective = bool(issue and purpose == "Retest")
            learn = task.copy()
            anchor = (
                s["supporting"][-1]
                if corrective and s["supporting"]
                else links.get(code, "")
            )

            learn_key = f"{code}/study/{issue or 0}/{sha256(str(anchor).encode()).hexdigest()[:12]}"
            learn.update(
                key=learn_key,
                kind="Corrective learning" if corrective else "New concept learning",
                group="Correction" if corrective else "Learning",
                minutes=rules["correction_minutes" if corrective else "lesson_minutes"],
                required="Notebook correction" if corrective else "Reviewed resource",
                resource=links.get(code, ""),
                criteria="Self-report completion of this study activity. Independent evidence is still required.",
                priority=rank + 1,
                item=None,
                blocks=[
                    b
                    for b in blocks
                    if b not in inventory[code, purpose]
                    and not b.startswith("No fresh eligible")
                ],
                explanation="Review the linked mistake and work through the correction."
                if corrective
                else "Study the resource on the reviewed placement.",
            )
            tasks.append(learn)
            task["requires"] = learn_key
            guide = guided.get(code)
            if corrective and guide and issue not in assisted:
                tasks.append(
                    learn
                    | dict(
                        key=f"{code}/Guided/{issue}/{guide.pk}",
                        kind="Guided practice",
                        group="Correction",
                        item=guide.pk,
                        minutes=ceil(guide.seconds / 60),
                        required="Guided",
                        priority=rank + 1,
                        criteria="Submit an assisted practice response.",
                        resource="",
                        requires=learn_key,
                        explanation="Optional fresh guided exercise for this correction.",
                    )
                )
    foundations = {d for t in tasks for d in t["deps"]}
    try:
        from intelligence.historical_learning import (
            bounded_aggregate_weight as _hist_bw,
        )
    except Exception:
        _hist_bw = None
    _hist_cache = {}
    for t in tasks:
        t["availability"] = "Blocked" if t["blocks"] else "Eligible"
        t["lifecycle"] = "Blocked" if t["blocks"] else "Deferred"
        if t["code"] in foundations:
            t["priority"] += rules["investigate"]
            t["reasons"] = t["reasons"] + ["reviewed prerequisite"]
            t["explanation"] += (
                " Investigate the foundation before the dependent objective."
            )
        # Apply bounded aggregate historical tie-breaker ONCE per task (never double-counted!)
        if _hist_bw is not None and not t.get("historical_meta"):
            cid = t["code"]
            if cid not in _hist_cache:
                _hist_cache[cid] = _hist_bw(cid)
            meta = _hist_cache[cid]
            t["priority"] = round(t["priority"] + meta["weight"], 4)
            t["historical_meta"] = meta
    return tasks, source


def schedule(
    tasks,
    calendar,
    pref,
    rules,
    *,
    locks=(),
    prior=(),
    completed=(),
    backlog=(),
    used_groups=None,
    recent_session=(None, 0),
):
    """Place each known requirement once; never assume an assessment outcome."""
    remaining = {t["key"]: dict(t) for t in tasks if t["key"] not in completed}
    due_times = {
        k: timezone.localtime(datetime.fromisoformat(t["due"]))
        for k, t in remaining.items()
        if t["due"]
    }
    done = set(completed)
    order = {key: i for i, key in enumerate(prior)}
    days = []
    eligible = {k: t for k, t in remaining.items() if not t["blocks"] and t["minutes"]}
    for day, budget, slots in calendar:
        queues = {
            t["group"]
            for t in eligible.values()
            if t.get("skip_day") != day.isoformat()
            and (not t["due"] or due_times[t["key"]].date() <= day)
        }
        rows = []
        used = 0
        groups = Counter()
        subjects = Counter()
        last_end, continuous = recent_session if not days else (None, 0)
        last_subject = None
        block_minutes = 0
        focus_target = max(25, min(45, pref.session_minutes or 45))
        # Determine how many distinct subjects have eligible tasks this day
        avail_subjects = {
            t["subject"]
            for t in eligible.values()
            if t.get("skip_day") != day.isoformat()
            and (not t["due"] or due_times[t["key"]].date() <= day)
        }
        subj_block_cap = max(
            focus_target,
            (budget + max(1, len(avail_subjects)) - 1) // max(1, len(avail_subjects))
            if len(avail_subjects) > 1
            else budget,
        )
        consumed = used_groups if used_groups and not days else Counter()
        for a, b in slots:
            cursor = a
            if last_end is None or cursor - last_end >= pref.break_minutes:
                continuous = 0
                last_subject = None
                block_minutes = 0
            while cursor < b and used < budget:
                # Rotate the first feasible opportunity when both queues compete.
                balance_order = (
                    ("Learning", "Revision")
                    if day.toordinal() % 2
                    else ("Revision", "Learning")
                )
                reserve = (
                    next((g for g in balance_order if not groups[g]), None)
                    if queues.issuperset(balance_order) and rules["balance"]
                    else None
                )
                best = None
                for t in eligible.values():
                    n = t["minutes"]
                    if (
                        t.get("skip_day") == day.isoformat()
                        or t["requires"]
                        and t["requires"] not in done
                        or n > pref.session_minutes
                        or used + n > budget
                        or consumed[t["group"]] + groups[t["group"]] + n
                        > rules["limits"][t["group"]]
                    ):
                        continue
                    start = cursor
                    if t["key"] in due_times:
                        due = due_times[t["key"]]
                        if day < due.date():
                            continue
                        if day == due.date():
                            start = max(
                                start,
                                due.hour * 60
                                + due.minute
                                + int(bool(due.second or due.microsecond)),
                            )
                    gap = (
                        start - last_end if last_end is not None else pref.break_minutes
                    )
                    pause = (
                        max(0, pref.break_minutes - gap)
                        if continuous + n > pref.session_minutes
                        else 0
                    )
                    start += pause
                    if start + n > b:
                        continue
                    score = (
                        t["priority"]
                        + int(t["key"] in order) * rules["stability"]
                        + int(t["key"] in backlog) * rules["backlog"]
                        - rules["balance"]
                        * (subjects[t["subject"]] + groups[t["group"]])
                        // max(1, pref.session_minutes)
                    )
                    # Track eligible subjects currently behind so none get starved all day!
                    other_zero_exists = any(
                        s != last_subject and subjects[s] == 0
                        for s in (
                            t2["subject"]
                            for t2 in eligible.values()
                            if t2.get("skip_day") != day.isoformat()
                            and (not t2["due"] or due_times[t2["key"]].date() <= day)
                        )
                    )
                    # Stay on short tasks (<=10 min) inside a coherent focus block (25–45 min)
                    # until EITHER the block reaches focus_target OR the subject exceeds its fair budget
                    # while another eligible subject still has 0 minutes!
                    subject_over_budget = bool(
                        last_subject
                        and other_zero_exists
                        and subjects[last_subject] >= subj_block_cap
                    )
                    rotate_away = bool(
                        last_subject
                        and n <= 10
                        and t["subject"] == last_subject
                        and (block_minutes >= focus_target or subject_over_budget)
                        and other_zero_exists
                        and not t.get("due")
                    )
                    keep_subject = bool(
                        last_subject
                        and n <= 10
                        and block_minutes < focus_target
                        and not subject_over_budget
                        and t["subject"] != last_subject
                        and not t.get("due")
                    )
                    choice = (
                        start,
                        t["key"] not in locks,
                        bool(reserve and t["group"] != reserve),
                        rotate_away,
                        keep_subject,
                        -score,
                        order.get(t["key"], 10**7),
                        n,
                        t["key"],
                    )
                    if best is None or choice < best[0]:
                        best = choice, t, pause
                if not best:
                    break
                choice, t, pause = best
                start = choice[0]
                if pause:
                    rows.append(
                        dict(
                            kind="Break",
                            minutes=pause,
                            start=clock_label(start - pause),
                            end=clock_label(start),
                        )
                    )
                if last_end is None or start - last_end >= pref.break_minutes:
                    continuous = 0
                    last_subject = None
                    block_minutes = 0
                n = t["minutes"]
                cursor = start + n
                continuous += n
                last_end = cursor
                if last_subject == t["subject"]:
                    block_minutes += n
                else:
                    block_minutes = n
                    last_subject = t["subject"]
                used += n
                groups[t["group"]] += n
                subjects[t["subject"]] += n
                rows.append(
                    t
                    | dict(
                        start=clock_label(start),
                        end=clock_label(cursor),
                        lifecycle="Planned",
                        start_minute=start,
                        end_minute=cursor,
                        locked=t["key"] in locks,
                        carried=t["key"] in backlog,
                        allocation="Protected by student"
                        if t["key"] in locks
                        else "Balance new learning and revision"
                        if reserve == t["group"]
                        else "Earlier unfinished work"
                        if t["key"] in backlog
                        else "Best fit by priority and time",
                    )
                )
                eligible.pop(t["key"])
                remaining.pop(t["key"])
                done.add(t["key"])
        days.append(
            dict(
                date=day.isoformat(),
                capacity=budget,
                study=used,
                breaks=sum(t["minutes"] for t in rows if t["kind"] == "Break"),
                subjects=dict(subjects),
                groups=dict(groups),
                rows=rows,
            )
        )
    return days, list(remaining.values())


def build(user, mode, *, at=None, horizon=None):
    at = timezone.localtime(at or timezone.now())
    day = at.date()
    pref = PlanningPreferences.objects.filter(user=user).first() or PlanningPreferences(
        user=user
    )
    policy = PlanningPolicy.objects.order_by("-pk").first() or PlanningPolicy(
        version="planning-v1"
    )
    rules = policy.rules
    tasks, source = candidates(user, mode, at, rules, pref)
    prior = (
        StudyPlan.objects.filter(user=user, workspace=mode, day=day)
        .order_by("-generation")
        .first()
    )

    limit = pref.exam_date or (
        timezone.localdate(m.horizon) if (m := mastery.policy()).horizon else None
    )
    n = rules["horizon_days"] if horizon is None else horizon
    if type(n) is not int or not 1 <= n <= 7:
        raise ValueError("Use a planning horizon from one to seven days.")
    target = pref.syllabus_target
    end = limit or target
    nights = max(n, min(366, (end - day).days + 1)) if end else n
    overrides = dict(
        user.dailyavailability_set.filter(
            date__gte=day, date__lt=day + timedelta(days=nights)
        ).values_list("date", "minutes")
    )
    windows = periods(pref.windows)
    commitments = periods(pref.commitments)
    coaching, suggestions = project(
        user,
        mode,
        at,
        nights,
        pref,
        tasks,
        source,
        buffer_percent=rules["buffer_percent"],
    )
    calendar_info = []
    works = list(
        PlannedWork.objects.filter(user=user, workspace=mode).select_related("attempt")
    )
    finished = {
        w.key
        for w in works
        if status(w) in ("Completed", "In progress", "Submitted", "Skipped")
    }
    locks = {w.key for w in works if w.locked or status(w) == "Studying"}
    postponed = {w.key for w in works if status(w, day) == "Deferred"}
    for task in tasks:
        if task["key"] in postponed:
            task["skip_day"] = day.isoformat()
    # Use estimates for questions and explicit self reports for lessons.
    activity = []
    for submitted, seconds, purpose in user.attempt_set.filter(
        submitted__date=day, submitted__lte=at, invalid=False, workspace=mode
    ).values_list("submitted", "question__seconds", "question__purpose"):
        group = {
            "Retention": "Revision",
            "Retest": "Correction",
            "Guided": "Correction",
        }.get(purpose, "Assessment")
        activity.append((submitted, ceil(seconds / 60), group))
    activity.extend(
        (w.changed, w.reported_minutes, w.events[-1]["group"])
        for w in works
        if w.status == "Completed"
        and w.events
        and w.changed <= at
        and timezone.localdate(w.changed) == day
    )
    consumed = Counter()
    last_end = None
    continuous = 0
    for stamp, minutes, group in sorted(activity):
        consumed[group] += minutes
        local = timezone.localtime(stamp)
        end_minute = (
            local.hour * 60
            + local.minute
            + int(bool(local.second or local.microsecond))
        )
        if last_end is None or end_minute - minutes - last_end >= pref.break_minutes:
            continuous = 0
        continuous += minutes
        last_end = end_minute
    spent = sum(consumed.values())
    minute = at.hour * 60 + at.minute
    open_now = any(a <= minute < b for a, b in windows[day.weekday()]) and not any(
        a <= minute < b for a, b in commitments[day.weekday()]
    )
    calendar = []
    for i in range(nights):
        d = day + timedelta(days=i)
        idx = d.weekday()
        busy, fixed, conflicts = reserve(coaching[d], windows[idx], commitments[idx])
        occupied = list(commitments)
        occupied[idx] = commitments[idx] + busy
        if not i and any(x <= minute < y for x, y in busy):
            open_now = False
        total = overrides.get(
            d,
            0
            if DAYS[idx] in [v.strip() for v in pref.rest_days.split(",")]
            else pref.weekend_minutes
            if idx >= 5 and pref.weekend_minutes is not None
            else user.profile.minutes,
        )
        if fixed > total:
            conflicts.append(
                f"Coaching exceeds availability by {fixed - total} minutes"
            )
        capacity, slots = availability(
            d,
            pref,
            user.profile.minutes,
            overrides.get(d),
            rules,
            windows,
            occupied,
            at.hour * 60 + at.minute + int(bool(at.second or at.microsecond))
            if i == 0
            else 0,
            spent if i == 0 else 0,
            fixed,
        )
        if limit and d > limit:
            capacity = 0
        if i < n:
            calendar_info.append(
                dict(
                    total=total,
                    fixed=fixed,
                    classes=[
                        r
                        | dict(start=clock_label(r["start"]), end=clock_label(r["end"]))
                        for r in coaching[d]
                    ],
                    conflicts=conflicts,
                    windows=[clock_label(x) + "–" + clock_label(y) for x, y in slots],
                )
            )
        calendar.append((d, capacity, slots))
    latest_ids = (
        StudyPlan.objects.filter(
            user=user,
            workspace=mode,
            day__lt=day,
            day__gte=day - timedelta(days=rules["carry_days"]),
        )
        .values("day")
        .annotate(last=Max("pk"))
        .values("last")
    )
    backlog = set(postponed)
    for old in StudyPlan.objects.filter(pk__in=latest_ids).only("snapshot"):
        backlog.update(t["key"] for t in old.snapshot["days"][0]["rows"] if "key" in t)
    old_keys = (
        [r["key"] for r in prior.snapshot["days"][0]["rows"] if "key" in r]
        if prior
        else []
    )
    days, left = schedule(
        tasks,
        calendar[:n],
        pref,
        rules,
        prior=old_keys,
        locks=locks,
        completed=finished,
        backlog=backlog,
        used_groups=consumed,
        recent_session=(last_end, continuous),
    )
    for result, info in zip(days, calendar_info):
        result.update(info)
        result["flexible"] = sum(
            r["minutes"] for r in result["rows"] if r.get("coaching")
        )
        result["independent_capacity"] = result["capacity"] - result["flexible"]
        for r in result["rows"]:
            if (
                r.get("deadline")
                and result["date"] + "T" + r["end"] > r["deadline"][:16]
            ):
                result["conflicts"].append(
                    r["name"] + " scheduled after homework deadline"
                )
    for t in left:
        t["locked"] = t["key"] in locks
        if not t["blocks"]:
            t["deferral"] = (
                "Requires earlier study activity"
                if t["requires"] and t["requires"] not in finished
                else "No feasible window within available days and workload limits"
            )
    workload = sum(
        t["minutes"] or 0 for t in tasks if not t["blocks"] and t["key"] not in finished
    )
    capacity = sum(c for d, c, _ in calendar if not limit or d <= limit)

    observed = user.attempt_set.filter(
        workspace=mode,
        submitted__date=day,
        submitted__lte=at,
        diagnostic_item__session__ended__isnull=False,
    ).aggregate(seconds=Sum("diagnostic_item__seconds"))["seconds"]
    previous = (
        {t["key"]: t for t in prior.snapshot["days"][0]["rows"] if "key" in t}
        if prior
        else {}
    )
    today_keys = set(t["key"] for t in days[0]["rows"] if "key" in t)
    inputs = model_to_dict(pref, exclude=["id", "user"])
    for k in ("exam_date", "syllabus_target"):
        inputs[k] = str(inputs[k]) if inputs[k] else None
    return dict(
        lock_conflicts=[
            w.events[-1]["label"]
            for w in works
            if w.locked
            and w.events
            and status(w, day) == "Planned"
            and w.key not in today_keys
        ],
        days=days,
        coaching=suggestions,
        open_now=open_now,
        blocked=[t for t in left if t["blocks"]],
        deferred=[t for t in left if not t["blocks"]],
        workload=workload,
        observed_diagnostic_seconds=round(observed) if observed is not None else None,
        estimated_finish=max((d["date"] for d in days if d["study"]), default=None)
        if not any(not t["blocks"] for t in left)
        else None,
        capacity=capacity,
        study_days=sum(c > 0 for _, c, _ in calendar),
        shortfall=max(0, workload - capacity),
        horizon=str(limit) if limit else None,
        horizon_end=str(min(limit, calendar[-1][0]) if limit else calendar[-1][0]),
        target_capacity=sum(c for d, c, _ in calendar if d <= target)
        if target
        else None,
        defaults=user.profile.minutes,
        overrides={str(k): v for k, v in overrides.items()},
        syllabus=next(
            (s.get("syllabus") for s in source["states"].values() if s.get("syllabus")),
            None,
        ),
        preferences=inputs,
        spent=spent,
        consumed=dict(consumed),
        policy=policy.version,
        rules=rules,
        mastery_policy=source["policy"],
        workspace=mode,
        base=prior.pk if prior else 0,
        preserved=[
            dict(
                key=w.key,
                status=status(w),
                attempt=w.attempt_id,
                reported=w.reported_minutes,
            )
            for w in works
            if status(w) in ("In progress", "Studying")
            or timezone.localdate(w.changed) == day
            and status(w) != "Planned"
        ],
        active=source["active"],
        coverage=sum(bool(s["independent"]) for s in source["states"].values()),
        objectives=len(source["states"]),
        delta=dict(
            moved=[
                f"{t['kind']} · {t['name']} from {previous[t['key']]['start']} to {t['start']}"
                for t in days[0]["rows"]
                if t.get("key") in previous
                and t["start"] != previous[t["key"]]["start"]
            ],
            added=[
                t["kind"] + " · " + t["name"]
                for t in days[0]["rows"]
                if "key" in t and t["key"] not in previous
            ],
            removed=[
                t["kind"] + " · " + t["name"]
                for t in (prior.snapshot["days"][0]["rows"] if prior else [])
                if "key" in t and t["key"] not in today_keys
            ],
        ),
    )
