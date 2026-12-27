from django.db import DatabaseError
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .models import Usage
from .providers import availability, enabled
from .rag import LANG, TASKS, answer


@sensitive_post_parameters("query")
@never_cache
@require_http_methods(["GET", "POST"])
def lab(request):
    workspace = request.session.get("workspace", "Demo")
    active = enabled() and workspace in ("Reviewed", "Demo")
    result = None
    history = []
    try:
        if active:
            if request.method == "POST":
                data = request.POST
                result = answer(
                    request.user,
                    workspace,
                    data.get("query", ""),
                    data.get("purpose", "explain"),
                    data.get("language", "Hinglish"),
                )
            history = list(
                Usage.objects.filter(owner=request.user, workspace=workspace).order_by(
                    "-pk"
                )[:12]
            )
    except DatabaseError:
        result = {"status": "unavailable"}
    return render(
        request,
        "ai_lab.html",
        dict(
            page="Source lab",
            active=active,
            workspace=workspace,
            providers=availability(),
            result=result,
            history=history,
            languages=LANG,
            purposes=[p for p in TASKS if p != "candidate" or request.user.is_staff],
        ),
    )
