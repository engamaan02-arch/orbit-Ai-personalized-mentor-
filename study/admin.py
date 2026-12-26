from django import forms
from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db.models import CharField, OuterRef, Subquery
from django.db.models.functions import Cast
from django.urls import path, reverse
from django.utils.html import format_html

from . import bank_views as bank
from . import map_views
from .content import event
from .models import (
    AcademicSource,
    CoachingActivity,
    Concept,
    Correction,
    Dependency,
    DiagnosticItem,
    DiagnosticPolicy,
    DiagnosticSession,
    GradeChange,
    ImportBatch,
    MasteryPolicy,
    PlanningPolicy,
    Question,
    ReviewEvent,
    SyllabusNode,
    SyllabusVersion,
)


@admin.register(Concept)
class Syllabus(admin.ModelAdmin):
    search_fields = ("name", "code", "subject", "chapter")

    def get_readonly_fields(self, request, obj=None):
        return ("code", "version", "subject") if obj else ()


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
        if data.get("prerequisites") and data.get("concept") in data["prerequisites"]:
            self.add_error("prerequisites", "Remove the primary concept.")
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
    autocomplete_fields = ("reference", "concept", "secondary", "prerequisites")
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
        for q in queryset.prefetch_related("secondary", "prerequisites"):
            row = {f.name: getattr(q, f.attname) for f in q._meta.fields}
            row["secondary"] = [c.pk for c in q.secondary.all()]
            row["prerequisites"] = [c.pk for c in q.prerequisites.all()]
            rows.append(row)
        return bank.attachment(rows, "question-versions")


class AcademicAdmin(admin.ModelAdmin):
    list_per_page = 40

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SyllabusVersion)
class Versions(AcademicAdmin):
    change_list_template = "map/list.html"
    list_display = (
        "code",
        "year",
        "state",
        "title",
        "organization",
        "checked",
        "reviewer",
        "imported_by",
        "created",
    )
    search_fields = ("code", "title", "organization")
    list_filter = ("state", "year")

    def get_urls(self):
        return [
            path(
                "inventory/",
                self.admin_site.admin_view(map_views.manage),
                name="syllabus_inventory",
            )
        ] + super().get_urls()

    def get_readonly_fields(self, request, obj=None):
        audit = ("reviewer", "imported_by", "created", "digest")
        return audit + (
            (
                "code",
                "exam",
                "year",
                "title",
                "organization",
                "url",
                "published",
                "checksum",
                "expected_units",
            )
            if obj
            else ()
        )

    def save_model(self, request, obj, form, change):
        if obj.state == "Official":
            obj.reviewer = request.user.get_username()
        super().save_model(request, obj, form, change)


class DecisionForm(forms.ModelForm):
    review_note = forms.CharField(
        required=False,
        max_length=1500,
        widget=forms.Textarea(attrs={"rows": 3}),
        help_text="Record evidence for decisions. Notes are visible in admin History.",
    )
    dispute = forms.BooleanField(
        required=False,
        help_text="Flag as disputed. Set review to Candidate and explain why.",
    )

    def clean(self):
        data = super().clean()
        if data.get("dispute") and data.get("review") != "Candidate":
            self.add_error("review", "Disputed items must remain candidates.")
        if (
            data.get("dispute")
            or "review" in self.changed_data
            or data.get("review") in ("Reviewed", "Rejected")
        ) and not data.get("review_note"):
            self.add_error("review_note", "Document this decision.")
        return data


class Disputes(admin.SimpleListFilter):
    title = "Last decision"
    parameter_name = "disputed"

    def lookups(self, request, model_admin):
        return [("yes", "Disputed")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            latest = LogEntry.objects.filter(
                content_type=ContentType.objects.get_for_model(queryset.model),
                object_id=Cast(OuterRef("pk"), CharField()),
                change_message__startswith="Academic decision ",
            ).order_by("-action_time", "-pk")
            return queryset.annotate(
                last_decision=Subquery(latest.values("change_message")[:1])
            ).filter(last_decision__startswith="Academic decision Disputed ")


class ReviewAdmin(AcademicAdmin):
    form = DecisionForm
    readonly_fields = ("provenance",)

    @admin.display(description="Syllabus provenance")
    def provenance(self, obj):
        if not obj:
            return "Select a version."
        return format_html(
            '<a href="{}">{} · {} · {}</a>',
            obj.version.url,
            obj.version.organization,
            obj.version.year,
            obj.version.state,
        )

    def construct_change_message(self, request, form, formsets, add=False):
        note = form.cleaned_data.get("review_note")
        if note:
            status = (
                "Disputed" if form.cleaned_data.get("dispute") else form.instance.review
            )
            fields = ", ".join(form.changed_data)
            return f"Academic decision {status} · {note} · Fields {fields}"
        return super().construct_change_message(request, form, formsets, add)


@admin.register(SyllabusNode)
class Nodes(ReviewAdmin):
    list_display = (
        "name",
        "code",
        "version",
        "kind",
        "subject",
        "parent",
        "review",
        "active",
    )
    list_select_related = ("version", "parent")
    list_filter = (
        Disputes,
        "version",
        "subject",
        "kind",
        "strand",
        "grade",
        "review",
        "active",
    )
    search_fields = ("code", "name", "concept__code", "description")
    autocomplete_fields = ("parent", "concept", "version")

    def get_readonly_fields(self, request, obj=None):
        if not obj:
            return self.readonly_fields
        return self.readonly_fields + (
            "version",
            "code",
            "parent",
            "kind",
            "subject",
            "concept",
        )


@admin.register(Dependency)
class Relationships(ReviewAdmin):
    list_display = ("source", "target", "version", "kind", "priority", "review")
    list_select_related = ("source", "target", "version")
    search_fields = (
        "source__code",
        "target__code",
        "source__name",
        "target__name",
        "rationale",
    )
    list_filter = (Disputes, "version", "review", "kind")
    autocomplete_fields = ("source", "target", "version")


@admin.register(PlanningPolicy)
class PlannerPolicies(ReadOnly):
    list_display = ("version",)

    def has_add_permission(self, request):
        return request.user.has_perm("study.add_planningpolicy")


@admin.register(MasteryPolicy)
class LearningPolicies(ReadOnly):
    list_display = ("version", "created", "horizon")

    def has_add_permission(self, request):
        return request.user.has_perm("study.add_masterypolicy")


@admin.register(DiagnosticPolicy)
class Policies(ReadOnly):
    change_list_template = "admin/diagnostic_policies.html"

    def changelist_view(self, request, extra_context=None):
        from .diagnostics import readiness

        ctx = extra_context or {}
        if request.user.has_perms(
            [
                "study.view_question",
                "study.view_diagnosticpolicy",
                "study.view_syllabusnode",
            ]
        ):
            ctx["inventory"] = readiness()
        return super().changelist_view(request, ctx)

    list_display = ("version", "academic_ready", "created", "coverage")

    def has_add_permission(self, request):
        return request.user.has_perm("study.add_diagnosticpolicy")

    @admin.display(description="Inventory")
    def coverage(self, obj):
        return format_html(
            '<a href="{}">Check approved families</a>', reverse("admin:bank_coverage")
        )


@admin.register(DiagnosticSession)
class Diagnostics(ReadOnly):
    list_display = (
        "id",
        "user",
        "workspace",
        "stage",
        "state",
        "started",
        "outdated",
        "items",
    )
    list_filter = ("workspace", "state", "stage", "outdated")
    search_fields = ("user__username",)
    list_select_related = ("user",)

    @admin.display(description="Evidence")
    def items(self, obj):
        return format_html(
            '<a href="{}?session__id__exact={}">Selection log</a>',
            reverse("admin:study_diagnosticitem_changelist"),
            obj.pk,
        )


@admin.register(DiagnosticItem)
class Selections(ReadOnly):
    list_display = ("session", "position", "stage", "attempt", "seconds", "changes")
    list_select_related = ("session", "attempt")
    list_filter = ("stage",)
    search_fields = ("attempt__question__code", "session__user__username")


@admin.register(CoachingActivity)
class CoachingReview(ReadOnly):
    list_display = (
        "title",
        "subject",
        "chapter",
        "syllabus",
        "mapping",
        "review_version",
        "reviewed",
    )

    @admin.display(description="Revision")
    def review_version(self, obj):
        from django.utils.html import format_html

        return format_html(
            '{}<input type="hidden" name="seen_{}" value="{}">',
            obj.revision,
            obj.pk,
            obj.revision,
        )

    actions = ("review",)

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .filter(enrollment__workspace="Reviewed")
            .exclude(enrollment__user=request.user)
        )

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("study.review_coaching_mapping")

    def has_review_permission(self, request):
        return self.has_view_permission(request)

    def get_readonly_fields(self, request, obj=None):
        return self.list_display

    fields = list_display

    @admin.action(
        permissions=["review"], description="Review selected concept coverage links"
    )
    def review(self, request, queryset):
        from django.core.exceptions import ValidationError

        from .coaching import map_topics

        for row in queryset:
            try:
                if request.POST.get(f"seen_{row.pk}") != str(row.revision):
                    raise ValidationError(
                        "Review the current version before confirming."
                    )
                map_topics(row, request.user, row.revision, row.mapping, True)
            except ValidationError as exc:
                self.message_user(request, " ".join(exc.messages), level="error")
