from django.contrib import admin
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .diagnostic_report import current
from .engine import queue
from .graph import Graph, compare
from .knowledge import Tree, context, profiles, supply
from .models import SyllabusVersion
from .syllabus import LIMIT, load, parse


def knowledge(request, version=None, code=None):
    from .preview import concept_learning_bundle
    from .workspace_resolver import resolve_workspace

    mode = resolve_workspace(request)
    if getattr(request, "_orbit_running_diag", False):
        return redirect("diagnostics")
    allowed_states = (
        ["Draft", "Provisional", "Official"]
        if mode == "Preview"
        else ["Provisional", "Official"]
    )
    versions = list(
        SyllabusVersion.objects.filter(state__in=allowed_states).order_by(
            "-year", "-created"
        )
    )
    selected = version or request.GET.get("version")
    if selected:
        v = next((x for x in versions if x.pk == selected), None)
        if not v:
            from django.http import Http404 as _H404

            raise _H404("No SyllabusVersion matches the given query.")
    else:
        v = versions[0] if versions else None
    ctx = dict(page="Knowledge map", versions=versions, version=v, mode=mode)
    diagnostic = current(request.user, mode, v)
    ctx.update(diagnostic=diagnostic)
    if not v:
        return render(request, "map/index.html", ctx)
    tree = Tree(v)
    rows = queue(request.user, mode)
    data = profiles(tree, request.user, mode, queue_rows=rows)
    for k, p in data.items():
        p["finding"] = diagnostic.get("findings", {}).get(k)
    if code:
        if code not in data:
            raise Http404
        details = context(tree, data, code, mode)
        n = tree.concepts[code]
        candidate = details["investigation"]["candidate"]
        actions = {r["question"].pk: r for r in rows if r["question"]}
        preview_bundle = concept_learning_bundle(code) if mode == "Preview" else None
        hist_profile = None
        hist_rec = None
        if mode == "Preview":
            from intelligence.historical_learning import (
                get_concept_historical_profile,
                recommend_learning_action,
            )
            from intelligence.pyq_engine import (
                bounded_planner_historical_weight,
                next_progression_stage,
            )

            hist_profile = get_concept_historical_profile(code, authorized=True)
            hist_rec = recommend_learning_action(request.user, code, mode)
            pyq_progression = next_progression_stage(request.user, code, mode)
            pyq_weight = bounded_planner_historical_weight(code)
        else:
            pyq_progression = None
            pyq_weight = None
        return render(
            request,
            "map/detail.html",
            ctx
            | details
            | dict(
                node=n,
                paths=[
                    tree.ancestors(p)
                    for p in tree.nodes.values()
                    if p.concept_id == code
                ],
                row=actions.get(data[code]["item"]),
                candidate=data.get(candidate),
                probe=actions.get(details["investigation"].get("item")),
                preview_bundle=preview_bundle,
                hist_profile=hist_profile,
                hist_rec=hist_rec,
                pyq_progression=pyq_progression,
                pyq_weight=pyq_weight,
            ),
        )
    f = request.GET
    query = f.get("q", "").strip().casefold()
    groups = {}
    for n in tree.nodes.values():
        if not n.concept_id:
            continue
        path = tree.ancestors(n)
        p = data[n.concept_id]
        if any(
            f.get(k) and f[k] != value
            for k, value in (
                ("subject", n.subject),
                ("status", p["status"]),
                ("grade", n.grade),
                ("strand", n.strand),
            )
        ):
            continue
        if (
            query
            and query
            not in " ".join(
                [n.concept_id, n.description] + [x.name for x in path + [n]]
            ).casefold()
        ):
            continue
        groups.setdefault(path[1], []).append((path, n, p))
    units = []
    for unit, entries in groups.items():
        chapters = {}
        for path, n, p in entries:
            chapters.setdefault(path[2], {}).setdefault(path[3], []).append((n, p))
        for chapter, topics in chapters.items():
            chapter.metrics = tree.coverage(
                data, [n for pairs in topics.values() for n, _ in pairs]
            )
            for topic, pairs in topics.items():
                topic.metrics = tree.coverage(data, [n for n, _ in pairs])
        units.append((unit, chapters, tree.coverage(data, [n for _, n, _ in entries])))
    selected_nodes = [n for entries in groups.values() for _, n, _ in entries]
    params = f.copy()
    params.pop("page", None)
    return render(
        request,
        "map/index.html",
        ctx
        | dict(
            units=Paginator(units, 6).get_page(f.get("page")),
            filters=f,
            params=params.urlencode(),
            subjects=sorted({n.subject for n in tree.concepts.values()}),
            states=sorted({p["status"] for p in data.values()}),
            grades=sorted({n.grade for n in tree.nodes.values() if n.grade}),
            strands=sorted({n.strand for n in tree.nodes.values() if n.strand}),
            stats=tree.coverage(data, selected_nodes),
            subject_stats={
                subject: tree.coverage(
                    data, [n for n in selected_nodes if n.subject == subject]
                )
                for subject in sorted({n.subject for n in selected_nodes})
            },
            mapping=tree.mapping(),
        ),
    )


def manage(request):
    u = request.user
    if not u.has_perms(
        [
            "study.view_syllabusversion",
            "study.view_syllabusnode",
            "study.view_dependency",
        ]
    ):
        raise PermissionDenied
    versions = SyllabusVersion.objects.all().order_by("-created")
    ctx = admin.site.each_context(request) | dict(
        title="Syllabus inventory", versions=versions
    )
    if request.method == "POST":
        if not u.has_perms(
            [
                "study.add_" + name
                for name in ("syllabusversion", "syllabusnode", "dependency", "concept")
            ]
        ):
            raise PermissionDenied
        try:
            if request.POST.get("confirm") == "yes":
                actor, rows = signing.loads(
                    request.POST["token"], salt="syllabus", max_age=900
                )
                if actor != u.pk:
                    raise PermissionDenied
                dry = False
            else:
                file = request.FILES["file"]
                rows = parse(file.name, file.read(LIMIT + 1))
                dry = True
            v, counts, status = load(rows, u.get_username(), dry=dry)
            ctx.update(report=counts, proposed=v, status=status)
            if status == "Preview":
                ctx["token"] = signing.dumps(
                    (u.pk, rows), salt="syllabus", compress=True
                )
        except (KeyError, signing.BadSignature, ValidationError) as exc:
            ctx["error"] = (
                " ".join(exc.messages)
                if isinstance(exc, ValidationError)
                else "Missing or expired preview. Upload again."
            )
    if request.GET.get("version"):
        v = get_object_or_404(versions, pk=request.GET["version"])
        tree = Tree(v)
        bank = supply("Reviewed")
        ctx.update(
            selected=v,
            mapping=tree.mapping(),
            stock=sum(k in bank for k in tree.concepts),
            gaps=[n for k, n in tree.concepts.items() if k not in bank][:50],
            pending=v.edges.filter(review="Candidate").count(),
        )
        try:
            Graph(
                v.edges.filter(kind="Required")
                .exclude(review="Rejected")
                .values_list("source_id", "target_id")
            ).order()
            ctx["graph"] = "Required dependencies are acyclic."
        except ValidationError as exc:
            ctx["graph"] = " ".join(exc.messages)
        if request.GET.get("against"):
            ctx["diff"] = list(
                compare(v, get_object_or_404(versions, pk=request.GET["against"]))
            )
    return render(request, "map/manage.html", ctx)
