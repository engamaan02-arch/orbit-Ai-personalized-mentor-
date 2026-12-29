"""Staff decisions, publication gates and inventory selection."""

from copy import copy

from django.contrib.staticfiles import finders
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import F, Min, Q
from django.utils.timezone import now

from .models import Question, ReviewEvent
from .validation import identify, validate

MODES = ("Demo", "Preview", "Reviewed", "Independent")
CLASSIFICATIONS = (
    "Exact duplicate",
    "Related question",
    "Same question family",
    "Independent question",
    "Translation",
    "Revised version",
)
SOURCE_READY = Q(
    reference__verified=True,
    reference__syllabus=F("syllabus"),
    reference__checked__isnull=False,
    reference__can_store=True,
    reference__can_import=True,
    reference__can_redistribute=True,
) & ~Q(reference__category="Demo")
APPROVED = (
    Q(state="Approved", demo=False, reviewed_at__isnull=False)
    & SOURCE_READY
    & ~Q(code__startswith="p5e-gap-")
    & (~Q(reference_id="orbit-10k-drafts") | Q(purpose="Guided"))
)
RESERVED = Q(reserved=True) | Q(purpose__in=["Mock", "Simulation"])


def inventory(mode, user=None, *, purposes=None):
    if mode not in MODES:
        raise ValueError("Unknown workspace.")
    if mode == "Preview":
        from .preview import preview_substantive_q

        pool = Question.objects.filter(preview_substantive_q())
        if purposes is not None:
            pool = pool.filter(purpose__in=purposes)
        if user is not None:
            pool = pool.exclude(
                family__in=user.attempt_set.filter(workspace="Preview").values("family")
            )
        return pool
    pool = Question.objects.filter(
        Q(state="Demo", demo=True) if mode == "Demo" else APPROVED
    )
    holdouts = (
        Question.objects.filter(RESERVED)
        .exclude(state__in=["Pending", "Draft", "Rejected"])
        .values("family")
    )
    if mode == "Independent":
        pool = pool.filter(
            reserved=True, purpose__in=["Mock", "Simulation", "Sectional"]
        )
    else:
        pool = pool.exclude(family__in=holdouts)
    if purposes is not None:
        pool = pool.filter(purpose__in=purposes)
    if user is not None:
        pool = pool.exclude(family__in=user.attempt_set.values("family"))
    return pool


def first_items(user, mode):
    ids = (
        inventory(mode, user)
        .order_by()
        .values("concept_id", "purpose")
        .annotate(first=Min("pk"))
        .values("first")
    )
    return {(q.concept_id, q.purpose): q for q in Question.objects.filter(pk__in=ids)}


def reviewer(user):
    if (
        not user.is_active
        or not user.is_staff
        or not user.has_perm("study.review_question")
    ):
        raise PermissionDenied
    return user.get_username()


def event(q, user, action, evidence, **details):
    return ReviewEvent.objects.create(
        question=q,
        actor=user.get_username(),
        action=action,
        evidence=evidence,
        details=details,
    )


def matches(q):
    return Question.objects.filter(
        Q(shape=q.shape) | Q(family=q.family) | Q(fingerprint=q.fingerprint)
    ).exclude(code=q.code)


def gate(q, *, correction=False):
    validate(q)
    if q.code.startswith("p5e-gap-"):
        raise ValidationError(
            "Coverage placeholders cannot be published. Author a substantive replacement."
        )
    if q.reference_id == "orbit-10k-drafts" and q.purpose != "Guided":
        raise ValidationError("Original 10K family variants are guided practice only.")
    if (
        q.demo
        or q.authoring == "Demo"
        or not Question.objects.filter(SOURCE_READY, pk=q.pk).exists()
    ):
        raise ValidationError(
            "Approval requires non-demo content and a verified source with explicit permissions."
        )
    if q.syllabus != q.reference.syllabus:
        raise ValidationError("Check the syllabus against this source.")
    if q.diagram and not finders.find("diagrams/" + q.diagram):
        raise ValidationError("Diagram unavailable.")
    if q.prerequisites.filter(pk=q.concept_id).exists():
        raise ValidationError("Primary concept repeated as prerequisite.")
    if q.secondary.filter(pk=q.concept_id).exists():
        raise ValidationError("Primary concept repeated as secondary.")
    if correction:
        return
    if (
        matches(q).filter(fingerprint=q.fingerprint).exists()
        or q.classification == "Exact duplicate"
    ):
        raise ValidationError("Exact duplicate. Reject or revise it.")
    if matches(q).exclude(family=q.family).exists() and q.classification not in (
        "Independent question",
        "Related question",
    ):
        raise ValidationError("Resolve similar questions before publishing.")
    if (
        Question.objects.filter(family=q.family)
        .exclude(code=q.code)
        .exclude(reserved=q.reserved)
        .exists()
    ):
        raise ValidationError("Reservation must cover the entire family.")


def clone(q, **fields):
    new = copy(q)
    new.pk = None
    new._state.adding = True
    new._prefetched_objects_cache = {}
    new.version = (
        Question.objects.filter(code=q.code).order_by("-version").first().version + 1
    )
    new.state = "Draft"
    new.reviewer = ""
    new.reviewed_at = None
    new.notes = ""
    new.batch = None
    for k, v in fields.items():
        setattr(new, k, v)
    identify(new)
    new.save()
    new.secondary.set(q.secondary.all())
    new.prerequisites.set(q.prerequisites.all())
    return new


@transaction.atomic
def decide(pk, user, action, evidence, classification=""):
    actor = reviewer(user)
    q = Question.objects.select_for_update().get(pk=pk)
    if not evidence.strip():
        raise ValidationError("Record evidence or a reason.")
    if action == "Revise":
        new = clone(q)
        event(new, user, action, evidence, previous=q.pk)
        return new
    if action == "Classify":
        if classification not in CLASSIFICATIONS or q.state not in ("Draft", "Pending"):
            raise ValidationError("Classify an unpublished candidate.")
        if (
            classification in ("Same question family", "Translation", "Revised version")
            and not matches(q).filter(family=q.family).exists()
        ):
            raise ValidationError("Edit the draft to use the matching family first.")
        Question.objects.filter(pk=pk).update(classification=classification)
        event(q, user, action, evidence, classification=classification)
        return q
    if action not in [
        "Draft",
        "Pending",
        "Approved",
        "Rejected",
        "Disputed",
        "Archived",
        "Demo",
    ]:
        raise ValidationError("Unknown decision.")
    if q.state == "Archived" or (
        action in ["Draft", "Pending"] and (q.attempt_set.exists() or q.reviewed_at)
    ):
        raise ValidationError("Create a revision of frozen content.")
    if action in ("Approved", "Demo"):
        if q.state not in ("Draft", "Pending"):
            raise ValidationError("Submit a draft or pending candidate.")
        if action == "Approved":
            gate(q)
        elif not q.demo or not q.reference_id or q.reference.category != "Demo":
            raise ValidationError("Demo source required.")
        if Question.objects.filter(code=q.code, version__gt=q.version).exists():
            raise ValidationError("Review the newest version.")
        old = Question.objects.filter(
            code=q.code, state__in=["Approved", "Demo"]
        ).exclude(pk=pk)
        for earlier in old:
            event(earlier, user, "Superseded", evidence, replacement=pk)
        old.update(state="Archived", updated=now())
    Question.objects.filter(pk=pk).update(
        state=action,
        notes=evidence,
        reviewer=actor,
        reviewed_at=now() if action in ("Approved", "Demo") else q.reviewed_at,
        updated=now(),
    )
    event(q, user, action, evidence, previous=q.state)
    q.refresh_from_db()
    return q
