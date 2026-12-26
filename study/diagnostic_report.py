"""Serializable session evidence. Keep the original close-time snapshot separately."""

from collections import defaultdict

from .diagnostics import SUBJECTS, sequence


def observation(item):
    a = item.attempt
    cause = getattr(getattr(a, "mistake", None), "cause", "Unclassified")
    result = (
        ("Correct" if a.correct else "Incorrect")
        if a.answer is not None
        else ("Unknown" if a.confidence == "I don't know" else "Skipped")
    )
    return dict(
        id=a.pk,
        skill=item.selection["skill"],
        stage=item.stage,
        result=result,
        confidence=a.confidence,
        independent=a.independent,
        family=a.family,
        date=a.submitted.isoformat(),
        seconds=round(item.seconds, 1),
        changes=item.changes,
        hints=0,
        reason=item.selection["reason"],
        signals=[code.replace("_", " ") for code in item.selection["codes"]],
        probe_for=item.selection["probe_for"],
        reported=cause if cause != "Unclassified" else "",
        effective=a.effective_id or a.question_id,
    )


def finding(rows, threshold):
    direct = [r for r in rows if r["independent"]]
    positive = [r["id"] for r in direct if r["result"] == "Correct"]
    negative = [r["id"] for r in direct if r["result"] == "Incorrect"]
    confirmed = any(r["stage"] == 3 for r in direct)
    reasons = []
    if positive and negative:
        state = "Inconsistent performance"
        reasons.append("Independent answers disagree. Collect another fresh example.")
    elif confirmed and len(negative) >= threshold:
        state = "Confirmed difficulty"
        reasons.append(
            f"At least {threshold} independent errors including a fresh confirmation."
        )
    elif len(negative) >= 2:
        state = "Repeated difficulty"
        reasons.append(
            "Repeated independent errors observed. The confirmation policy is unmet."
        )
    elif negative:
        state = "Suspected weakness"
        reasons.append("A single independent miss needs investigation.")
    elif confirmed and len(positive) >= 2:
        state = "Observed strength"
        reasons.append(
            "Independent successes include confirmation. Retention is still unknown."
        )
    else:
        state = "Insufficient evidence"
        reasons.append("More independent evidence is required.")
    if (
        sum(r["confidence"] == "Fully confident" and r["id"] in negative for r in rows)
        >= 2
    ):
        reasons.append(
            "Possible misconception. Explain your reasoning before deciding on a cause."
        )
    if any(r["confidence"] == "Guess" for r in rows):
        reasons.append(
            "Possible guessing was self-reported. Guesses are excluded from independent accuracy."
        )
    if len(negative) >= 2:
        for skill, pattern in [
            ("formula", "formula recall"),
            ("calculation", "calculation"),
            ("application", "application"),
            ("interpret", "interpretation"),
        ]:
            if (
                sum(skill in r["skill"].lower() and r["id"] in negative for r in rows)
                >= 2
            ):
                reasons.append(
                    f"Possible {pattern} difficulty. Check the steps on another example."
                )
        if positive:
            reasons.append(
                "Check for a possible slip or a misread question before assuming a conceptual gap."
            )
    if negative:
        reasons.append(
            "The answers alone cannot distinguish recall, calculation, application, interpretation or a slip."
        )
    action = (
        "Review the steps in your notebook. Use a fresh corrective retest when available."
        if negative
        else (
            "Check retention when due."
            if state == "Observed strength"
            else "Request another independent check."
        )
    )
    return dict(
        state=state,
        reasons=reasons,
        positive=positive,
        negative=negative,
        confirmation=confirmed,
        sufficient=state in ("Confirmed difficulty", "Observed strength"),
        action=action,
        families=len({r["family"] for r in direct}),
        last=rows[-1]["date"],
        responses=rows,
    )


def report(session):
    catalog = session.config["scope"]
    groups = defaultdict(list)
    probes = []
    excluded = []
    items = sequence(session)
    allowed = None
    if session.workspace == "Reviewed":
        from .mastery import catalog as live_catalog
        from .mastery import eligible

        version, mapping = live_catalog(session.workspace, session.syllabus)
        allowed = set(
            eligible(session.workspace, version, mapping)
            .filter(
                pk__in=[i.attempt.effective_id or i.attempt.question_id for i in items]
            )
            .values_list("pk", flat=True)
        )
    for item in items:
        a = item.attempt
        if a.invalid or (
            allowed is not None and (a.effective_id or a.question_id) not in allowed
        ):
            excluded.append(a.pk)
        elif a.submitted:
            row = observation(item)
            k = a.question.concept_id
            groups[k].append(row)
            if row["probe_for"]:
                target = row["probe_for"]
                probes.append(
                    dict(
                        target=target,
                        original=catalog[target]["name"],
                        foundation=k,
                        name=catalog[k]["name"],
                        result=row["result"],
                        attempt=a.pk,
                    )
                )
    findings = {
        k: dict(
            **catalog[k],
            **finding(rows, session.config["rules"]["confirmation_errors"]),
        )
        for k, rows in groups.items()
    }
    rows = [r for items in groups.values() for r in items]
    subjects = []
    gaps = []
    for subject in SUBJECTS:
        ids = [k for k, m in catalog.items() if m["subject"] == subject]
        sampled = [k for k in ids if k in groups]
        independent = [r for k in sampled for r in groups[k] if r["independent"]]
        subjects.append(
            dict(
                name=subject,
                total=len(ids),
                sampled=len(sampled),
                assessed=sum(bool(findings[k]["families"]) for k in sampled),
                correct=sum(r["result"] == "Correct" for r in independent),
                independent=len(independent),
            )
        )
        if len(sampled) < session.config["rules"]["allocation"][subject]:
            gaps.append(
                f"{subject} sampling goal unmet. Check limits and eligible families."
            )
    for k, f in findings.items():
        if not f["confirmation"]:
            gaps.append(f"{f['name']} needs fresh independent confirmation.")
        f["probes"] = [p for p in probes if p["target"] == k]
    outcomes = {
        x: sum(r["result"] == x for r in rows)
        for x in ("Correct", "Incorrect", "Skipped", "Unknown")
    }
    return dict(
        subjects=subjects,
        scope=len(catalog),
        findings=findings,
        probes=probes,
        unknown={k: v["name"] for k, v in catalog.items() if k not in groups},
        independent=sum(r["independent"] for r in rows),
        assisted=0,
        excluded=excluded,
        correct=sum(s["correct"] for s in subjects),
        attempted=outcomes["Correct"] + outcomes["Incorrect"],
        outcomes=outcomes,
        gaps=gaps,
        stops=session.stops,
        state=session.state,
        strengths=[k for k, f in findings.items() if f["state"] == "Observed strength"],
        weak=[k for k, f in findings.items() if f["negative"]],
        confirmed=[
            k for k, f in findings.items() if f["state"] == "Confirmed difficulty"
        ],
    )


def current(user, workspace, version=None):
    """Latest diagnostic with superseded findings suppressed after newer practice."""
    sessions = user.diagnostics.filter(
        ended__isnull=False, workspace=workspace
    ).exclude(state="Cancelled")
    if version and workspace == "Reviewed":
        sessions = sessions.filter(syllabus=version)
    session = sessions.order_by("-ended").first()
    if not session:
        return {}
    data = report(session)
    later = set(
        user.attempt_set.filter(
            workspace=workspace,
            invalid=False,
            submitted__gt=session.ended,
            independent=True,
        ).values_list("question__concept_id", flat=True)
    )
    for key in later:
        data["findings"].pop(key, None)
        data["unknown"].pop(key, None)
    for key in ("strengths", "weak", "confirmed"):
        data[key] = [k for k in data[key] if k not in later]
    data["probes"] = [
        p
        for p in data["probes"]
        if p["target"] not in later and p["foundation"] not in later
    ]
    for f in data["findings"].values():
        f["probes"] = [p for p in f["probes"] if p["foundation"] not in later]
    data.update(
        session=session.pk, date=session.ended.isoformat(), superseded=sorted(later)
    )
    return data


def diagnostic_state(user, workspace):
    """Answer-free, user-scoped context for future first-party services."""
    from .diagnostics import budget
    from .engine import queue

    active = user.diagnostics.filter(workspace=workspace, ended=None).first()
    if active:
        return dict(
            workspace=workspace,
            session=active.pk,
            stage=active.stage,
            state=active.state,
            stops=active.stops,
            budget=budget(active, sequence(active)),
        )
    latest = user.diagnostics.filter(workspace=workspace).order_by("-started").first()
    data = current(user, workspace)
    recommendations = []
    for row in queue(user, workspace):
        k = row["concept"].pk
        issue = row["issue"]
        if issue or k in data.get("findings", {}):
            recommendations.append(
                dict(
                    concept=k,
                    status=row["status"],
                    task=row["reason"] if row["mode"] else None,
                    issue=issue.pk if issue else None,
                    mode=row["mode"],
                    available=bool(row["question"]),
                    guided=bool(row["guided"]),
                    due=row["due"].isoformat() if row["due"] else None,
                )
            )
    return dict(
        workspace=workspace,
        state=latest.state if latest else "Not started",
        stops=latest.stops if latest else [],
        profile=data,
        recommendations=recommendations,
    )
