from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .diagnostic_report import report
from .diagnostics import begin, budget, policy, sequence, transition
from .engine import queue
from .models import DiagnosticSession


class Limits(forms.Form):
    workspace = forms.ChoiceField(
        choices=[
            ("Demo", "Demo · unverified"),
            ("Reviewed", "Reviewed · approval required"),
        ]
    )
    questions = forms.IntegerField(
        label="Questions per stage", min_value=1, max_value=30, required=False
    )
    minutes = forms.IntegerField(
        label="Minutes per stage", min_value=1, max_value=180, required=False
    )

    def __init__(self, *args, allow_preview=False, **kwargs):
        super().__init__(*args, **kwargs)
        if allow_preview:
            self.fields["workspace"].choices = [
                ("Preview", "Preview · full-syllabus provisional (50 chapters)"),
                ("Demo", "Demo · unverified (3 concepts)"),
                ("Reviewed", "Reviewed · approval required"),
            ]


def overview(request):
    from .preview import can_use_preview
    from .workspace_resolver import resolve_workspace

    if not hasattr(request.user, "profile"):
        return redirect("/settings/")
    sessions = request.user.diagnostics.order_by("-started")
    active = sessions.filter(ended=None).first()
    allow_preview = can_use_preview(request.user)
    mode = resolve_workspace(request)
    form = Limits(
        request.POST if request.method == "POST" else None,
        allow_preview=allow_preview,
        initial={"workspace": mode if mode in ("Demo", "Preview") else "Reviewed"},
    )
    if form.is_valid():
        data = form.cleaned_data
        mode = data.pop("workspace")
        try:
            session = begin(request.user, mode, **data)
        except ValidationError as exc:
            form.add_error(None, exc)
        except IntegrityError:
            form.add_error(None, "Another check started. Reload to resume.")
        else:
            request.session["workspace"] = mode
            return redirect("diagnostic_session", session.pk)
    from .models import MockExamSession

    history = sessions.exclude(ended=None)
    latest_done = history.exclude(state="Cancelled").first()
    active_baseline_mock = (
        MockExamSession.objects.filter(
            user=request.user,
            blueprint__code="baseline_diagnostic_180_provisional",
            state="Running",
        )
        .order_by("-started_at")
        .first()
    )
    done_baseline_mock = (
        MockExamSession.objects.filter(
            user=request.user,
            blueprint__code="baseline_diagnostic_180_provisional",
            state__in=("Submitted", "Expired"),
        )
        .order_by("-submitted_at")
        .first()
    )
    return render(
        request,
        "diagnostics.html",
        dict(
            page="Diagnostics",
            form=form,
            active=active,
            active_baseline_mock=active_baseline_mock,
            done_baseline_mock=done_baseline_mock,
            latest_done=latest_done,
            policy=policy(),
            history=history,
            other=request.user.attempt_set.filter(submitted=None).first(),
        ),
    )


def session_page(request, pk):
    s = get_object_or_404(DiagnosticSession, user=request.user, pk=pk)
    if request.method == "POST":
        try:
            rev = int(request.POST["revision"])
        except (ValueError, KeyError):
            return HttpResponse(status=400)
        try:
            transition(request.user, pk, request.POST.get("command"), rev)
        except ValidationError as exc:
            messages.warning(request, exc.messages[0])
        return redirect("diagnostic_session", pk)
    ctx = dict(page="Diagnostic", s=s)
    if s.ended:
        from .journey_service import mark_step_complete
        from .models import StudentOnboarding

        ob = StudentOnboarding.objects.filter(user=request.user).first()
        onboarding_pending = bool(ob and 9 not in (ob.completed_steps or []))
        if onboarding_pending and s.state != "Cancelled" and 4 not in (ob.completed_steps or []):
            mark_step_complete(request.user, 4)
        ctx["onboarding_pending"] = onboarding_pending
        archive = request.GET.get("snapshot") == "1"
        live = report(s)
        ctx.update(
            data=s.snapshot if archive else live,
            archive=archive,
            eligibility_changed=set(live["excluded"])
            != set(s.snapshot.get("excluded", [])),
        )
        if (
            not archive
            and s.state != "Cancelled"
            and not request.user.diagnostics.filter(ended=None).exists()
        ):
            if request.session.get("workspace", "Demo") == s.workspace:
                ctx["actions"] = [
                    row
                    for row in queue(request.user, s.workspace)
                    if row["concept"].pk in ctx["data"]["findings"]
                    and row["issue"]
                    and row["mode"]
                ]
            else:
                ctx["switch"] = True
        return render(request, "diagnostic_report.html", ctx)
    items = sequence(s)
    if items and not items[-1].attempt.submitted and s.state == "Running":
        return redirect("quiz", items[-1].attempt_id)
    ctx.update(
        b=budget(s, items), submitted=sum(bool(i.attempt.submitted) for i in items)
    )
    return render(request, "diagnostic_stage.html", ctx)
