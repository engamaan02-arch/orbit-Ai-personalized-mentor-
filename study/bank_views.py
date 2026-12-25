import csv
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .content import CLASSIFICATIONS, SOURCE_READY, decide, inventory, matches
from .imports import LIMIT, commit, preview
from .models import Concept, ImportBatch, Question
from .regrade import correct
from .regrade import preview as correction_preview


def permit(request, permission):
    if not request.user.is_staff or not request.user.has_perm("study." + permission):
        raise PermissionDenied


def page(request, template, title, **kwargs):
    return render(
        request,
        "bank/" + template + ".html",
        {**admin.site.each_context(request), "title": title, **kwargs},
    )


def download(request, file):
    permit(request, "view_question")
    if file not in ["demo.csv", "demo.json", "template.csv", "template.json"]:
        raise Http404
    return FileResponse(
        open(Path(__file__).resolve().parents[1] / "examples" / file, "rb"),
        as_attachment=True,
    )


def attachment(data, name):
    return JsonResponse(
        data,
        safe=False,
        json_dumps_params={"indent": 2},
        headers={
            "Content-Disposition": f'attachment; filename="{name}.json"',
            "Cache-Control": "no-store",
        },
    )


class Upload(forms.Form):
    file = forms.FileField()


def upload(request):
    permit(request, "add_question")
    form = Upload()
    report = []
    token = ""
    try:
        if request.method == "POST":
            if "token" in request.POST:
                token = request.POST["token"]
                owner, name, text = signing.loads(
                    token, salt="orbit-import", max_age=1800
                )
                if request.user.pk != owner:
                    raise PermissionDenied
                raw = text.encode()
            else:
                form = Upload(request.POST, request.FILES)
                if not form.is_valid():
                    raise ValueError("Choose a file.")
                f = form.cleaned_data["file"]
                if f.size > LIMIT:
                    raise ValueError("File exceeds 1 MB.")
                raw = f.read(LIMIT + 1)
                name = f.name
                token = signing.dumps(
                    (request.user.pk, name, raw.decode()),
                    salt="orbit-import",
                    compress=True,
                )
            if request.POST.get("confirm") == "yes" and "token" in request.POST:
                batch = commit(name, raw, request.user.get_username())
                messages.success(
                    request,
                    f"Batch {batch.token} · {batch.count} pending candidates recorded.",
                )
                return redirect("admin:study_question_changelist")
            _, report = preview(name, raw)
            if "report" in request.POST:
                return attachment(report, "validation")
    except (ValueError, csv.Error, ValidationError, signing.BadSignature) as exc:
        if "report" in request.POST:
            return attachment([{"level": "Error", "message": str(exc)}], "validation")
        messages.error(request, str(exc))
        report = [dict(level="Error", message=str(exc))]
        if isinstance(exc, signing.BadSignature):
            token = ""
    counts = Counter(r["level"] for r in report)
    return page(
        request,
        "upload",
        "Import candidates",
        form=form,
        token=token,
        report=report,
        errors=counts["Error"],
        warnings=counts["Warning"],
        total=counts["Info"],
        batches=ImportBatch.objects.order_by("-created")[:20],
    )


def detail(request, pk):
    permit(request, "review_question")
    q = get_object_or_404(
        Question.objects.select_related("reference", "concept"), pk=pk
    )
    if request.method == "POST":
        try:
            obj = decide(
                pk,
                request.user,
                request.POST.get("action"),
                request.POST.get("evidence", ""),
                request.POST.get("classification", ""),
            )
            messages.success(request, "Review recorded.")
            return redirect("admin:bank_detail", obj.pk)
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
    return page(
        request,
        "detail",
        "Review " + str(q),
        q=q,
        options=enumerate(q.options),
        similar=matches(q)[:30],
        labels=CLASSIFICATIONS,
        versions=Question.objects.filter(code=q.code).order_by("-version"),
        usage=q.attempt_set.order_by("-pk")[:100],
        events=q.events.order_by("-pk"),
        actions=[
            "Pending",
            "Approved",
            "Rejected",
            "Draft",
            "Disputed",
            "Archived",
            "Revise",
            "Demo",
        ],
    )


class CorrectionForm(forms.Form):
    key = forms.ChoiceField(
        choices=[(str(i), v) for i, v in enumerate("ABCD")] + [("void", "Invalidate")]
    )
    reason = forms.CharField(max_length=1000, widget=forms.Textarea)
    explanation = forms.CharField(
        required=False, max_length=12000, widget=forms.Textarea
    )


def correction(request, pk):
    permit(request, "review_question")
    q = get_object_or_404(Question, pk=pk)
    form = CorrectionForm(request.POST or None)
    rows = []
    token = ""
    if form.is_valid():
        data = form.cleaned_data
        key = None if data["key"] == "void" else int(data["key"])
        rows, stamp = correction_preview(q, key)
        try:
            if request.POST.get("confirm") == "yes":
                signed = signing.loads(
                    request.POST.get("token", ""), salt="correction", max_age=1800
                )
                if signed[1:] != [data, request.user.pk, pk]:
                    raise ValidationError("Inputs changed. Preview again.")
                op = correct(
                    pk,
                    request.user,
                    key,
                    data["reason"],
                    data["explanation"],
                    signed[0],
                    True,
                )
                messages.success(request, f"Correction #{op.pk} recorded.")
                return redirect("admin:bank_detail", pk)
            token = signing.dumps([stamp, data, request.user.pk, pk], salt="correction")
        except (ValidationError, signing.BadSignature) as exc:
            messages.error(request, str(exc))
    return page(
        request,
        "correction",
        "Correct or invalidate " + str(q),
        form=form,
        q=q,
        rows=rows,
        token=token,
    )


def duplicate_pool():
    other = Question.objects.filter(
        Q(shape=OuterRef("shape"))
        | Q(fingerprint=OuterRef("fingerprint"))
        | Q(family=OuterRef("family"))
    ).exclude(code=OuterRef("code"))
    return Question.objects.filter(
        Exists(other), state__in=["Pending", "Draft"], classification=""
    )


FILTERS = {
    "Subject": "concept__subject",
    "Chapter": "concept__chapter",
    "Concept": "concept_id",
    "Difficulty": "difficulty",
    "Source": "reference_id",
    "Language": "language",
    "Status": "state",
    "Purpose": "purpose",
}


def coverage(request):
    permit(request, "view_question")
    conditions = {f: request.GET[f] for f in FILTERS.values() if request.GET.get(f)}
    pool = Question.objects.filter(**conditions)
    states = Counter()
    purposes = Counter()
    for state, purpose in pool.values_list("state", "purpose"):
        states[state] += 1
        purposes[purpose] += 1
    dup = duplicate_pool().filter(**conditions)
    learners = (
        User.objects.filter(profile__isnull=False).order_by("pk")
        if request.user.has_perm("study.view_attempt")
        else User.objects.none()
    )
    learner = None
    if request.GET.get("learner"):
        if not request.GET["learner"].isdigit() or len(request.GET["learner"]) > 16:
            raise Http404
        learner = get_object_or_404(learners, pk=request.GET["learner"])
    usable = inventory("Reviewed", learner).filter(**conditions)
    inventory_by_concept = defaultdict(lambda: defaultdict(set))
    for concept, purpose, family in usable.values_list(
        "concept_id", "purpose", "family"
    ):
        inventory_by_concept[concept][purpose].add(family)
    gaps = []
    for c in Concept.objects.filter(
        **{
            k.split("__")[-1] if "__" in k else "pk": v
            for k, v in conditions.items()
            if k.startswith("concept")
        }
    ):
        by_mode = inventory_by_concept[c.pk]
        needs = ["Diagnostic", "Guided", "Retest", "Retention"]
        missing = [p for p in needs if not by_mode[p]]
        # Hall's condition for choosing four distinct families.

        if not missing and any(
            len(set.union(*(by_mode[p] for p in part))) < n
            for n in range(2, 5)
            for part in combinations(needs, n)
        ):
            missing = ["Distinct families"]
        if missing:
            gaps.append((c, ", ".join(missing)))
    metrics = {
        "Total versions": pool.count(),
        "Distinct questions": pool.values("code").distinct().count(),
        "Mock reserves": pool.filter(
            reserved=True, purpose__in=["Mock", "Simulation"]
        ).count(),
        **{name: states[name] for name, _ in Question._meta.get_field("state").choices},
        "Duplicate candidates": dup.count(),
        "Missing explanations": pool.filter(explanation="").count(),
        "Missing approved sources": pool.exclude(SOURCE_READY).count(),
        "Practice families": usable.values("family").distinct().count(),
        "Independent families": inventory("Independent", learner)
        .filter(**conditions)
        .values("family")
        .distinct()
        .count(),
        "Reserved versions": pool.filter(reserved=True).count(),
        **{
            name: purposes[name]
            for name, _ in Question._meta.get_field("purpose").choices
        },
    }
    filters = [
        (
            label,
            f,
            request.GET.get(f),
            Question.objects.order_by(f).values_list(f, flat=True).distinct(),
        )
        for label, f in FILTERS.items()
    ]
    params = request.GET.copy()
    params.pop("page", None)
    return page(
        request,
        "coverage",
        "Content coverage",
        learners=learners,
        learner=learner,
        metrics=metrics,
        filters=filters,
        gaps=gaps,
        params=params.urlencode(),
        duplicates=Paginator(dup.order_by("pk"), 30).get_page(request.GET.get("page")),
    )
