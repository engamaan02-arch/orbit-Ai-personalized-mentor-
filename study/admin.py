from django.contrib import admin

from .models import Concept, Question


@admin.register(Concept)
class Syllabus(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return ("code", "version") if obj else ()


@admin.register(Question)
class Bank(admin.ModelAdmin):
    list_display = ["family", "version", "concept", "purpose", "state"]
    list_filter = ["concept", "state", "purpose"]

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj or not obj.attempt_set.exists()
        )
