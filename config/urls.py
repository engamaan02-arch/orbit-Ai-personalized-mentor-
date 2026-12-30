from django.contrib import admin
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import LogoutView
from django.http import JsonResponse
from django.urls import path

from intelligence import brain_views as brain
from intelligence import historical_views as historical
from intelligence import mentor_views as mentor
from intelligence import pyq_views as pyq
from intelligence import qi_views as qi
from intelligence.views import lab
from study import (
    analytics_views,
    auth_views,
    diagnostic_views,
    journey_views,
    map_views,
    mock_views,
    planner_views,
    preview_views,
)
from study import coaching_views as coach
from study import views as v


@login_not_required
def healthz(_request):
    """Lightweight liveness probe with zero PII, DB queries, or secrets."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    # Public Entry & Authentication
    path("welcome/", auth_views.welcome, name="welcome"),
    path("privacy/", auth_views.privacy, name="privacy"),
    path("terms/", auth_views.terms, name="terms"),
    path("register/", auth_views.register_view, name="register"),
    path("login/", auth_views.login_view, name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("verify-email/", auth_views.verify_email_notice, name="verify_email_notice"),
    path("verify-resend/", auth_views.verify_email_resend, name="verify_email_resend"),
    path(
        "verify-email/<str:token>/",
        auth_views.verify_email_token,
        name="verify_email_token",
    ),
    path("forgot-password/", auth_views.forgot_password, name="forgot_password"),
    path(
        "reset-password/<str:token>/",
        auth_views.reset_password_token,
        name="reset_password_token",
    ),
    path("change-password/", auth_views.change_password, name="change_password"),
    path("invites/", auth_views.invites_view, name="invites"),
    # Resumable Onboarding, Confidence Matrix, Full-Syllabus Diagnostic & Baseline
    path("onboarding/", journey_views.onboarding_home, name="onboarding_home"),
    path(
        "onboarding/profile/",
        journey_views.onboarding_profile,
        name="onboarding_profile",
    ),
    path(
        "onboarding/attempts/",
        journey_views.onboarding_attempts,
        name="onboarding_attempts",
    ),
    path(
        "onboarding/availability/",
        journey_views.onboarding_availability,
        name="onboarding_availability",
    ),
    path(
        "onboarding/confidence/",
        journey_views.onboarding_confidence,
        name="onboarding_confidence",
    ),
    path(
        "onboarding/confidence/save/",
        journey_views.save_confidence_api,
        name="save_confidence_api",
    ),
    path(
        "onboarding/diagnostic/",
        journey_views.onboarding_diagnostic,
        name="onboarding_diagnostic",
    ),
    path("baseline/", journey_views.baseline_report, name="baseline_report"),
    path(
        "onboarding/target/",
        journey_views.onboarding_target,
        name="onboarding_target",
    ),
    path(
        "onboarding/capacity/",
        journey_views.onboarding_capacity,
        name="onboarding_capacity",
    ),
    path(
        "onboarding/roadmap/",
        journey_views.onboarding_roadmap,
        name="onboarding_roadmap",
    ),
    path("continue/", journey_views.continue_learning_view, name="continue_learning"),
    # Authorized Isolated Private Preview Workspace
    path("preview/", preview_views.preview_home, name="preview_home"),
    path("preview/questions/", preview_views.preview_questions, name="preview_questions"),
    path(
        "preview/questions/<int:pk>/",
        preview_views.preview_question_detail,
        name="preview_question_detail",
    ),
    path(
        "preview/questions/<int:pk>/practice/",
        preview_views.preview_question_practice,
        name="preview_question_practice",
    ),
    path(
        "preview/access/",
        preview_views.preview_access_admin,
        name="preview_access_admin",
    ),
    # Existing Orbit Modules
    path("ai/", lab, name="ai_lab"),
    path("brain/", brain.brain_home, name="brain"),
    path("brain/confirm/", brain.brain_confirm, name="brain_confirm"),
    path("historical/", historical.historical_dashboard, name="historical_dashboard"),
    path("pyq/", pyq.pyq_home, name="pyq_home"),
    path("mocks/", mock_views.mock_hub, name="mock_hub"),
    path("mocks/start/", mock_views.mock_start, name="mock_start"),
    path("mocks/<uuid:public_id>/", mock_views.mock_take, name="mock_take"),
    path("mocks/<uuid:public_id>/save/", mock_views.mock_save, name="mock_save"),
    path("mocks/<uuid:public_id>/submit/", mock_views.mock_submit, name="mock_submit"),
    path("mocks/<uuid:public_id>/result/", mock_views.mock_result, name="mock_result"),
    path("analytics/", analytics_views.analytics_home, name="analytics_home"),
    path("report-question/", analytics_views.report_question, name="report_question"),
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
