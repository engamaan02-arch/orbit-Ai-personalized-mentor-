from django.contrib import admin
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LoginView, LogoutView
from django.http import JsonResponse
from django.urls import path

from intelligence import brain_views as brain
from intelligence import historical_views as historical
from intelligence import mentor_views as mentor
from intelligence import qi_views as qi
from intelligence.views import lab
from study import coaching_views as coach
from study import diagnostic_views, map_views, planner_views
from study import views as v


@login_not_required
def healthz(_request):
    """Lightweight liveness probe with zero PII, DB queries, or secrets."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("ai/", lab, name="ai_lab"),
    path("brain/", brain.brain_home, name="brain"),
    path("brain/confirm/", brain.brain_confirm, name="brain_confirm"),
    path("historical/", historical.historical_dashboard, name="historical_dashboard"),
    path("qi/", qi.qi_dashboard, name="qi_dashboard"),
    path("qi/<int:candidate_id>/", qi.qi_detail, name="qi_detail"),
    path("qi/<int:candidate_id>/review/", qi.qi_review, name="qi_review"),
    path("qi/<int:candidate_id>/handoff/", qi.qi_handoff, name="qi_handoff"),
    path("mentor/", mentor.mentor_home, name="mentor"),
    path("mentor/new/", mentor.mentor_new, name="mentor_new"),
    path("mentor/preferences/", mentor.mentor_preferences, name="mentor_preferences"),
    path("mentor/<int:session_id>/", mentor.mentor_home, name="mentor_session"),
    path(
        "mentor/session/<int:session_id>/delete/",
        mentor.mentor_delete_session,
        name="mentor_delete_session",
    ),
    path(
        "mentor/session/<int:session_id>/summary/",
        mentor.mentor_edit_summary,
        name="mentor_edit_summary",
    ),
    path("mentor/memory/note/", mentor.mentor_add_note, name="mentor_add_note"),
    path(
        "mentor/memory/note/<int:note_id>/",
        mentor.mentor_manage_note,
        name="mentor_manage_note",
    ),
    path(
        "mentor/memory/clear/", mentor.mentor_clear_memory, name="mentor_clear_memory"
    ),
    path(
        "mentor/turn/<int:turn_id>/feedback/",
        mentor.mentor_feedback,
        name="mentor_feedback",
    ),
    path("coaching/", coach.overview, name="coaching"),
    path("coaching/course/", coach.course),
    path("coaching/course/<int:pk>/", coach.course),
    path("coaching/schedule/<int:pk>/", coach.schedule),
    path("coaching/schedule/<int:pk>/<int:item>/", coach.schedule),
    path("coaching/activity/<int:pk>/", coach.update),
    path("planner/", planner_views.home, name="planner"),
    path("planner/availability/", planner_views.override),
    path("planner/settings/", planner_views.settings_page),
    path("planner/preview/", planner_views.generate),
    path("planner/<int:pk>/", planner_views.home),
    path("planner/<int:pk>/action/", planner_views.action),
    path("learning/", v.learning),
    path("learning/<slug:code>/", v.learning),
    path("revise/<slug:code>/", v.revise),
    path("diagnostics/", diagnostic_views.overview, name="diagnostics"),
    path(
        "diagnostics/<int:pk>/",
        diagnostic_views.session_page,
        name="diagnostic_session",
    ),
    path("map/", map_views.knowledge, name="knowledge"),
    path("map/<slug:version>/<slug:code>/", map_views.knowledge, name="objective"),
    path("admin/", admin.site.urls),
    path(
        "login/",
        LoginView.as_view(
            template_name="form.html", extra_context={"title": "Welcome back"}
        ),
    ),
    path("logout/", LogoutView.as_view()),
    path("", v.home),
    *[
        path(page.lower() + "/", v.home, {"page": page})
        for page in ("Practice", "Review", "Progress")
    ],
    path("settings/", v.edit, {"kind": "Settings"}),
    path("mock/", v.edit, {"kind": "External mock"}),
    path("mistake/<int:pk>/", v.edit, {"kind": "Mistake"}),
    path("workspace/", v.workspace),
    path("time/", v.time_today),
    path("start/<slug:code>/", v.start),
    path("quiz/<int:pk>/", v.quiz, name="quiz"),
    path("erase/", v.erase),
    path("export/", v.export),
]
