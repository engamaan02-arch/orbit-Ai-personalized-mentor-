"""Minimal read-only admin for staff review of MentorFeedback (never alters grades)."""

from django.contrib import admin

from .models import GenerationRequest, MentorFeedback, QuestionCandidate


@admin.register(MentorFeedback)
class MentorFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "rating", "difficulty", "reviewed", "created")
    list_filter = ("rating", "difficulty", "reviewed")
    readonly_fields = ("turn", "rating", "difficulty", "note", "created")
    actions = ("mark_reviewed",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Mark selected feedback as reviewed")
    def mark_reviewed(self, request, queryset):
        queryset.update(reviewed=True)


@admin.register(GenerationRequest)
class GenerationRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "workspace",
        "subject",
        "concept",
        "strategy",
        "state",
        "created",
    )
    list_filter = ("workspace", "subject", "state", "strategy")
    readonly_fields = [f.name for f in GenerationRequest._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(QuestionCandidate)
class QuestionCandidateAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "revision",
        "workspace",
        "subject",
        "screening_status",
        "review_status",
        "difficulty",
        "difficulty_calibrated",
    )
    list_filter = ("workspace", "subject", "screening_status", "review_status")
    readonly_fields = [f.name for f in QuestionCandidate._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
