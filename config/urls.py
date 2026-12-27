from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from intelligence.views import lab
from study import coaching_views as coach
from study import diagnostic_views, map_views, planner_views
from study import views as v

urlpatterns = [
    path("ai/", lab, name="ai_lab"),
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
