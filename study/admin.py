from django import forms
from django.contrib import admin
from django.urls import path, reverse
from django.utils.html import format_html

from . import bank_views as bank
from .content import event
from .models import (
    AcademicSource,
    Concept,
    Correction,
    GradeChange,
    ImportBatch,
    Question,
    ReviewEvent,
)


@admin.register(Concept)
class Syllabus(admin.ModelAdmin):
    search_fields = ("name", "code", "subject", "chapter")

    def get_readonly_fields(self, request, obj=None):
        return ("code", "version") if obj else ()


@admin.register(AcademicSource)
class Sources(admin.ModelAdmin):
    search_fields = ("code", "name", "provider")
    list_display = (
        "code",
        "name",
        "category",
        "verified",
        "can_import",
        "can_store",
        "can_redistribute",
        "checked",
    )
    list_filter = ("category", "verified")

    def get_readonly_fields(self, request, obj=None):
        return ("code", "category") if obj else ()


class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ImportBatch)
class Batches(ReadOnly):
    list_display = ("token", "created", "count", "operator")


@admin.register(ReviewEvent)
class Reviews(ReadOnly):
    list_display = ("question", "action", "actor", "created")


@admin.register(Correction)
class Corrections(ReadOnly):
    list_display = ("original", "replacement", "actor", "created")


@admin.register(GradeChange)
class Grades(ReadOnly):
    list_display = ("operation_id", "attempt_id")


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = "__all__"

    def clean(self):
        data = super().clean()
        ref = data.get("reference")
        if ref and (not ref.can_import or not ref.can_store):
            self.add_error(
                "reference", "This source does not allow import and storage."
            )
        if (
            not self.instance.pk
            and Question.objects.filter(code=data.get("code")).exists()
        ):
            self.add_error(
                "code", "Identifier already used. Create a revision from Review."
            )
        if (
            data.get("concept")
            and data.get("secondary")
            and data["concept"] in data["secondary"]
        ):
            self.add_error("secondary", "Remove the primary concept.")
        return data


@admin.register(Question)
class Bank(admin.ModelAdmin):
    form = QuestionForm
    change_list_template = "bank/list.html"
    list_display = [
        "code",
        "version",
        "concept",
        "purpose",
        "difficulty",
        "language",
        "badge",
        "review_link",
    ]
    list_filter = [
        "state",
        "purpose",
        "difficulty",
        "language",
        "concept__subject",
        "concept__chapter",
        "concept",
        "reference",
        "reserved",
    ]
    list_select_related = ("concept", "reference")
    list_per_page = 40
    search_fields = ("code", "family", "stem", "concept__name", "topic")
    autocomplete_fields = ("reference", "concept", "secondary")
    readonly_fields = (
        "version",
        "state",
        "reviewer",
        "fingerprint",
        "notes",
        "review_link",
    )
    actions = ["export_selected"]

    def get_readonly_fields(self, request, obj=None):
        extra = ("code",) if obj else ()
        if obj and obj.version > 1:
            extra += ("family", "reference", "authoring")
        return self.readonly_fields + extra

    def badge(self, obj):
        return format_html('<span class="orbit-badge">{}</span>', obj.state)

    def review_link(self, obj):
        if obj and obj.pk:
            return format_html(
                '<a href="{}">Review →</a>', reverse("admin:bank_detail", args=[obj.pk])
            )
        return "Save draft first"

    def get_urls(self):
        routes = [
            ("import/", bank.upload, "bank_import"),
            ("coverage/", bank.coverage, "bank_coverage"),
            ("examples/<str:file>/", bank.download, "bank_download"),
            ("<int:pk>/review/", bank.detail, "bank_detail"),
            ("<int:pk>/correct/", bank.correction, "bank_correction"),
        ]
        return [
            path(url, self.admin_site.admin_view(view), name=name)
            for url, view, name in routes
        ] + super().get_urls()

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            not obj
            or (obj.state in ("Draft", "Pending") and not obj.attempt_set.exists())
        )

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.classification = ""
        if change:
            obj.state = "Draft"
        super().save_model(request, obj, form, change)
        event(
            obj,
            request.user,
            "Edited" if change else "Created",
            "Structural checks passed",
            fields=form.changed_data,
        )

    @admin.action(description="Export selected versions as JSON", permissions=["view"])
    def export_selected(self, request, queryset):
        rows = []
        for q in queryset.prefetch_related("secondary"):
            row = {f.name: getattr(q, f.attname) for f in q._meta.fields}
            row["secondary"] = [c.pk for c in q.secondary.all()]
            rows.append(row)
        return bank.attachment(rows, "question-versions")
