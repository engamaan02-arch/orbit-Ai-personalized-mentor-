import uuid

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models as m
from django.utils.timezone import localdate

from . import mastery_policy, planning_rules
from .diagnostic_policy import defaults, validate_rules


def choices(words):
    return [(w, w) for w in words.split("|")]


class Profile(m.Model):
    exam_year = m.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(2000), MaxValueValidator(2100)],
    )
    physics_confidence = m.CharField(
        max_length=12, blank=True, choices=choices("Low|Moderate|High")
    )
    chemistry_confidence = m.CharField(
        max_length=12, blank=True, choices=choices("Low|Moderate|High")
    )
    biology_confidence = m.CharField(
        max_length=12, blank=True, choices=choices("Low|Moderate|High")
    )
    studied = m.CharField("Previously studied chapters", max_length=500, blank=True)
    coaching = m.CharField("Coaching status", max_length=150, blank=True)
    priorities = m.CharField("Preparation priorities", max_length=400, blank=True)
    user = m.OneToOneField(User, on_delete=m.CASCADE)
    name = m.CharField(max_length=60)
    language = m.CharField(
        max_length=20, choices=choices("English|Hindi|Hinglish"), default="English"
    )
    minutes = m.PositiveSmallIntegerField(
        "Daily free study minutes", default=30, validators=[MaxValueValidator(1440)]
    )
    target = m.PositiveSmallIntegerField(
        "Target score (optional)", blank=True, null=True
    )
    routine = m.TextField("Coaching, rest and commitments", blank=True)
    preferences = m.TextField("Resources, teachers and study methods", blank=True)
    background = m.TextField(
        "Previous NEET scores, exam experience, preparation history, strengths and gaps",
        blank=True,
    )


class PlanningPreferences(m.Model):
    user = m.OneToOneField(User, on_delete=m.CASCADE)
    examination = m.CharField(max_length=100, default="NEET")
    exam_date = m.DateField(null=True, blank=True)
    syllabus_target = m.DateField(null=True, blank=True)
    weekend_minutes = m.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MaxValueValidator(1440)],
        help_text="Leave blank to use your daily setting.",
    )
    windows = m.TextField(
        default="* 00:00-24:00",
        max_length=2000,
        validators=[planning_rules.periods],
        help_text="One local time range per line, e.g. Mon,Wed 09:00-12:00.",
    )
    commitments = m.TextField(
        blank=True,
        max_length=2000,
        validators=[planning_rules.periods],
        help_text="Unavailable time ranges in the same format.",
    )
    rest_days = m.CharField(
        blank=True, max_length=40, help_text="Comma-separated weekdays, e.g. Sat,Sun."
    )
    subject_order = m.CharField(
        blank=True, max_length=60, help_text="Comma-separated subject preferences."
    )
    session_minutes = m.PositiveSmallIntegerField(
        default=45, validators=[MinValueValidator(1), MaxValueValidator(1440)]
    )
    break_minutes = m.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(180)]
    )

    def clean(self):
        for field, allowed in (
            ("rest_days", planning_rules.DAYS),
            ("subject_order", planning_rules.SUBJECTS),
        ):
            parts = [s.strip() for s in getattr(self, field).split(",") if s.strip()]
            if len(set(parts)) != len(parts) or set(parts) - set(allowed):
                raise ValidationError(
                    {field: "Choose distinct values from " + ", ".join(allowed)}
                )


class PlanningPolicy(m.Model):
    version = m.SlugField(unique=True)
    rules = m.JSONField(
        default=planning_rules.defaults, validators=[planning_rules.validate_rules]
    )

    def save(self, *args, **kwargs):
        if not self._state.adding or self.version == "planning-v1":
            raise ValidationError("Create a new named policy version.")
        self.full_clean()
        super().save(*args, **kwargs)


class StudyPlan(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    workspace = m.CharField(max_length=20)
    day = m.DateField()
    generation = m.PositiveIntegerField()
    policy = m.SlugField()
    created = m.DateTimeField(auto_now_add=True)
    reason = m.CharField(max_length=200)
    snapshot = m.JSONField()

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "workspace", "day", "generation"],
                name="unique_daily_generation",
            )
        ]


class PlannedWork(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    workspace = m.CharField(max_length=20)
    key = m.CharField(max_length=220)
    locked = m.BooleanField(default=False)
    status = m.CharField(max_length=20, default="Planned")
    attempt = m.OneToOneField("Attempt", null=True, on_delete=m.SET_NULL)
    reported_minutes = m.PositiveSmallIntegerField(null=True)
    events = m.JSONField(default=list)
    changed = m.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "workspace", "key"], name="unique_requirement"
            )
        ]


class Concept(m.Model):
    code = m.SlugField(primary_key=True)
    subject = m.CharField(max_length=40)
    chapter = m.CharField(max_length=100)
    name = m.CharField(max_length=100)
    version = m.CharField(max_length=40, default="demo-v1")
    task = m.TextField()

    def __str__(self):
        return self.name


class AcademicSource(m.Model):
    code = m.SlugField(primary_key=True)
    category = m.CharField(
        max_length=30,
        choices=choices(
            "Official paper|Official key|NCERT|Original|Authorized material|AI candidate|Demo"
        ),
    )
    name = m.CharField(max_length=200)
    provider = m.CharField(max_length=160)
    reference = m.CharField(max_length=500)
    year = m.PositiveSmallIntegerField(null=True, blank=True)
    edition = m.CharField(max_length=80, blank=True)
    exam = m.CharField(max_length=80, default="NEET")
    syllabus = m.CharField(max_length=80)
    public = m.BooleanField(default=False)
    can_import = m.BooleanField(default=False)
    can_store = m.BooleanField(default=False)
    can_redistribute = m.BooleanField(default=False)
    verified = m.BooleanField(default=False)
    checked = m.DateField(null=True, blank=True)
    notes = m.TextField(blank=True)

    def clean(self):
        if self.verified and (
            not self.checked or self.checked > localdate() or self.category == "Demo"
        ):
            raise ValidationError(
                "Verification requires a non-demo source and an actual check date."
            )

    def __str__(self):
        return f"{self.code} · {self.name}"


class ImportBatch(m.Model):
    token = m.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    digest = m.CharField(max_length=64, unique=True)
    operator = m.CharField(max_length=150)
    created = m.DateTimeField(auto_now_add=True)
    count = m.PositiveIntegerField()
    report = m.JSONField(default=list)

    def __str__(self):
        return str(self.token)


def new_code():
    return uuid.uuid4().hex


class Question(m.Model):
    code = m.SlugField(default=new_code)
    topic = m.CharField(max_length=160, blank=True)
    prerequisites = m.ManyToManyField(
        Concept, blank=True, related_name="required_for_questions"
    )
    secondary = m.ManyToManyField(
        Concept, blank=True, related_name="secondary_questions"
    )
    difficulty = m.CharField(
        max_length=12, choices=choices("Easy|Medium|Hard|Unknown"), default="Unknown"
    )
    skill = m.CharField(max_length=80, default="Unclassified")
    kind = m.CharField(
        max_length=20, choices=choices("Single MCQ"), default="Single MCQ"
    )
    short = m.TextField(blank=True)
    seconds = m.PositiveIntegerField(
        default=120, validators=[MinValueValidator(1), MaxValueValidator(86400)]
    )
    language = m.CharField(
        max_length=16, choices=choices("English|Hindi|Hinglish"), default="English"
    )
    reference = m.ForeignKey(AcademicSource, on_delete=m.PROTECT, null=True)
    syllabus = m.CharField(max_length=80, default="demo-v1")
    reviewed_at = m.DateTimeField(null=True, editable=False)
    notes = m.TextField(blank=True)
    authoring = m.CharField(
        max_length=25, choices=choices("Human|AI|Transcribed|Demo"), default="Human"
    )
    diagram = m.CharField(
        max_length=200,
        blank=True,
        help_text="Authorized local path under static/diagrams, e.g. circuit.png",
    )
    notation = m.CharField(max_length=10, choices=choices("Plain|TeX"), default="Plain")
    reserved = m.BooleanField(default=False)
    demo = m.BooleanField(default=False, editable=False)
    fingerprint = m.CharField(max_length=64, editable=False, db_index=True, default="")
    shape = m.CharField(max_length=64, editable=False, db_index=True, default="")
    classification = m.CharField(max_length=32, blank=True, editable=False)
    created = m.DateTimeField(auto_now_add=True, null=True)
    updated = m.DateTimeField(auto_now=True, null=True)
    batch = m.ForeignKey(ImportBatch, null=True, editable=False, on_delete=m.PROTECT)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["code", "version"], name="question_version")
        ]
        indexes = [
            m.Index(fields=["state", "purpose", "concept"]),
            m.Index(fields=["family", "reserved"]),
        ]
        permissions = [
            ("review_question", "Review, approve and correct academic questions")
        ]

    def __str__(self):
        return f"{self.code} v{self.version}"

    shuffle_safe = m.BooleanField(
        default=False, help_text="Only enable for options independent of position."
    )
    concept = m.ForeignKey(Concept, on_delete=m.PROTECT)
    family = m.SlugField()
    version = m.PositiveIntegerField(default=1)
    purpose = m.CharField(
        max_length=20,
        choices=choices(
            "Diagnostic|Guided|Retest|Retention|Practice|Sectional|Mock|Simulation"
        ),
    )
    state = m.CharField(
        max_length=20,
        choices=choices("Draft|Pending|Approved|Rejected|Disputed|Archived|Demo"),
        default="Draft",
    )
    source = m.CharField(max_length=200)
    reviewer = m.CharField(max_length=100, blank=True)
    stem = m.TextField()
    options = m.JSONField()
    key = m.PositiveSmallIntegerField(validators=[MaxValueValidator(3)])
    explanation = m.TextField()

    def clean(self):
        from .validation import validate

        validate(self)

    def save(self, *args, **kwargs):
        from .validation import identify

        if self.pk and (
            self.attempt_set.exists()
            or Question.objects.filter(pk=self.pk)
            .exclude(state__in=["Draft", "Pending"])
            .exists()
        ):
            raise ValidationError("Frozen question. Create a revision.")
        if not self.reference_id:
            raise ValidationError("An academic source is required.")
        if self.state == "Approved":
            raise ValidationError("Use the human review workflow.")
        self.demo = (
            self.demo
            or self.state == "Demo"
            or self.authoring == "Demo"
            or bool(self.reference_id and self.reference.category == "Demo")
        )
        identify(self)
        self.full_clean()
        super().save(*args, **kwargs)


def original_order():
    return [0, 1, 2, 3]


class MasteryPolicy(m.Model):
    version = m.SlugField(unique=True)
    rules = m.JSONField(
        default=mastery_policy.defaults, validators=[mastery_policy.validate]
    )
    horizon = m.DateTimeField(
        null=True, blank=True, help_text="Optional planning deadline, set manually."
    )
    created = m.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.version == "evidence-v1":
            raise ValidationError("Reserved built-in version.")

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Publish a new policy version.")
        self.full_clean()
        super().save(*args, **kwargs)


class Attempt(m.Model):
    learning_context = m.JSONField(default=dict, editable=False)
    parked = m.BooleanField(default=False, editable=False)
    workspace = m.CharField(max_length=20, default="Demo", db_index=True)
    effective = m.ForeignKey(
        Question, null=True, on_delete=m.PROTECT, related_name="corrected_attempts"
    )
    invalid = m.BooleanField(default=False)

    @property
    def current(self):
        return self.effective or self.question

    option_order = m.JSONField(default=original_order, editable=False)

    @property
    def displayed_options(self):
        return [self.question.options[i] for i in self.option_order]

    @property
    def displayed_answer(self):
        return None if self.answer is None else self.option_order.index(self.answer)

    user = m.ForeignKey(User, on_delete=m.CASCADE)
    question = m.ForeignKey(Question, on_delete=m.PROTECT)
    family = m.SlugField()
    target = m.ForeignKey(
        "Mistake",
        null=True,
        on_delete=m.SET_NULL,
        related_name="checks",
        editable=False,
    )
    started = m.DateTimeField(auto_now_add=True)
    submitted = m.DateTimeField(null=True)
    answer = m.PositiveSmallIntegerField(null=True)
    confidence = m.CharField(
        max_length=30,
        blank=True,
        choices=choices(
            "Fully confident|Partially confident|Unsure|Guess|I don't know"
        ),
    )
    revision = m.PositiveIntegerField(default=0)
    correct = m.BooleanField(null=True)
    independent = m.BooleanField(default=False)
    estimator = m.CharField(max_length=20, default="distinct-v1")
    due = m.DateField(null=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["user", "family"], name="fresh_family"),
            m.UniqueConstraint(
                fields=["user"],
                condition=m.Q(submitted=None, parked=False),
                name="single_active",
            ),
        ]

    @property
    def selected(self):
        return (
            self.question.options[self.answer] if self.answer is not None else "Skipped"
        )

    @property
    def solution(self):
        return "Invalidated" if self.invalid else self.current.options[self.current.key]


class LearningEvent(m.Model):
    attempt = m.ForeignKey(Attempt, on_delete=m.CASCADE, related_name="learning_events")
    event = m.CharField(max_length=80)
    policy = m.SlugField()
    before = m.JSONField()
    after = m.JSONField()
    recorded = m.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["attempt", "event"], name="one_learning_event")
        ]


class Mistake(m.Model):
    origin = m.OneToOneField(Attempt, on_delete=m.CASCADE)
    legacy = m.JSONField(null=True, editable=False)
    recurrence_of = m.ForeignKey(
        "self",
        null=True,
        on_delete=m.SET_NULL,
        related_name="recurrences",
        editable=False,
    )
    cause = m.CharField(
        max_length=50,
        default="Unclassified",
        choices=choices(
            "Unclassified|Missing prerequisite|Conceptual misunderstanding|Formula recall failure|Factual recall failure|Application difficulty|Calculation error|Unit conversion error|Question misreading|Language comprehension issue|Time pressure|Poor exam strategy|Incorrect guessing|OMR marking error|Incomplete learning"
        ),
    )
    note = m.TextField(blank=True)
    status = m.CharField(max_length=32, default="Correction assigned")
    retest = m.ForeignKey(Attempt, null=True, on_delete=m.SET_NULL, related_name="+")
    retention = m.ForeignKey(Attempt, null=True, on_delete=m.SET_NULL, related_name="+")


class Mock(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    title = m.CharField(max_length=120)
    date = m.DateField()
    provider = m.CharField(max_length=100, blank=True)
    maximum = m.PositiveIntegerField()
    score = m.IntegerField()
    physics = m.IntegerField(null=True, blank=True)
    chemistry = m.IntegerField(null=True, blank=True)
    biology = m.IntegerField(null=True, blank=True)
    conditions = m.TextField("Conditions, timing and chapter observations", blank=True)

    def clean(self):
        errors = {}
        if self.date and self.date > localdate():
            errors["date"] = "A completed mock cannot be in the future."
        if not self.maximum or self.maximum < 0:
            errors["maximum"] = "Enter a positive maximum."
        elif self.score is not None and self.score > self.maximum:
            errors["score"] = "Score exceeds the maximum."
        parts = (self.physics, self.chemistry, self.biology)
        if self.score is not None and None not in parts and sum(parts) != self.score:
            errors["score"] = (
                f"Subject scores add up to {sum(parts)}. Check the total or the subject scores."
            )
        if errors:
            raise ValidationError(errors)


class DailyAvailability(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    date = m.DateField()
    minutes = m.PositiveSmallIntegerField(validators=[MaxValueValidator(1440)])

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["user", "date"], name="one_override_per_day"),
            m.CheckConstraint(condition=m.Q(minutes__lte=1440), name="minutes_in_day"),
        ]


class ReviewEvent(m.Model):
    question = m.ForeignKey(Question, on_delete=m.PROTECT, related_name="events")
    actor = m.CharField(max_length=150)
    action = m.CharField(max_length=60)
    evidence = m.TextField()
    created = m.DateTimeField(auto_now_add=True)
    details = m.JSONField(default=dict)


class Correction(m.Model):
    original = m.OneToOneField(Question, on_delete=m.PROTECT, related_name="correction")
    replacement = m.OneToOneField(
        Question, null=True, on_delete=m.PROTECT, related_name="replaces"
    )
    reason = m.TextField()
    actor = m.CharField(max_length=150)
    created = m.DateTimeField(auto_now_add=True)


class GradeChange(m.Model):
    operation = m.ForeignKey(Correction, on_delete=m.PROTECT)
    attempt = m.ForeignKey(Attempt, on_delete=m.CASCADE, related_name="changes")
    before = m.JSONField()
    after = m.JSONField()

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["operation", "attempt"], name="single_regrade")
        ]


class Dated(m.Model):
    created = m.DateTimeField(auto_now_add=True)
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SyllabusVersion(Dated):
    code = m.SlugField(primary_key=True)
    exam = m.CharField(max_length=60, default="NEET UG")
    year = m.PositiveSmallIntegerField(
        validators=[MinValueValidator(1900), MaxValueValidator(2200)]
    )
    state = m.CharField(
        max_length=15,
        choices=choices("Draft|Provisional|Official|Superseded|Archived"),
        default="Draft",
    )
    title = m.CharField(max_length=200)
    organization = m.CharField(max_length=100)
    url = m.URLField(max_length=500)
    published = m.DateField(null=True, blank=True)
    checksum = m.CharField(max_length=64, blank=True)
    checked = m.DateField(null=True, blank=True)
    reviewer = m.CharField(max_length=150, blank=True, editable=False)
    expected_units = m.PositiveIntegerField(null=True, blank=True)
    digest = m.CharField(max_length=64, editable=False, blank=True)
    imported_by = m.CharField(max_length=150, editable=False, blank=True)

    def __str__(self):
        return f"{self.code} · {self.state}"

    def clean(self):
        import re

        if self.checksum and not re.fullmatch("[0-9a-f]{64}", self.checksum):
            raise ValidationError("Use a lowercase SHA-256 checksum.")
        if self.state == "Official" and (
            not self.checked
            or not self.published
            or self.checked > localdate()
            or self.checked < self.published
        ):
            raise ValidationError(
                "Official status requires publication and valid human verification dates."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.state == "Official" and not self.reviewer:
            raise ValidationError("Record the verifying reviewer.")
        super().save(*args, **kwargs)


LEVELS = ("Subject", "Unit", "Chapter", "Topic", "Concept")
SUBJECTS = "Physics|Chemistry|Biology"
REVIEWS = "Candidate|Reviewed|Rejected"


class SyllabusNode(Dated):
    version = m.ForeignKey(SyllabusVersion, on_delete=m.PROTECT, related_name="nodes")
    code = m.SlugField()
    name = m.CharField(max_length=160)
    description = m.TextField(blank=True)
    kind = m.CharField(max_length=16, choices=choices("|".join(LEVELS)))
    parent = m.ForeignKey(
        "self", null=True, blank=True, on_delete=m.PROTECT, related_name="children"
    )
    position = m.PositiveIntegerField(default=0)
    subject = m.CharField(max_length=20, choices=choices(SUBJECTS))
    strand = m.CharField(
        max_length=20,
        blank=True,
        choices=choices("Botany|Zoology|Physical|Organic|Inorganic"),
    )
    grade = m.CharField(max_length=5, blank=True, choices=choices("11|12|11/12"))
    citation = m.CharField(max_length=120, blank=True)
    concept = m.ForeignKey(
        Concept, on_delete=m.PROTECT, null=True, blank=True, related_name="placements"
    )
    review = m.CharField(max_length=15, default="Candidate", choices=choices(REVIEWS))
    active = m.BooleanField(default=True)
    resource = m.URLField(
        blank=True, help_text="Permitted learning link. Visible after mapping review."
    )

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["version", "code"], name="unique_placement")
        ]
        indexes = [m.Index(fields=["version", "kind", "subject"])]
        ordering = ("position", "code")

    def __str__(self):
        return f"{self.version_id} / {self.name} ({self.code})"

    def clean(self):
        if self.kind not in LEVELS:
            raise ValidationError("Unknown hierarchy level.")
        i = LEVELS.index(self.kind)
        if bool(i) != bool(self.parent_id):
            raise ValidationError("Only a subject can be a root.")
        if i:
            p = self.parent
            if (
                p.kind != LEVELS[i - 1]
                or p.subject != self.subject
                or p.version_id != self.version_id
                or (self.active and not p.active)
            ):
                raise ValidationError(
                    "Use an active parent one level above in the same subject and version."
                )
        if self.strand and self.subject != (
            "Biology" if self.strand in ("Botany", "Zoology") else "Chemistry"
        ):
            raise ValidationError("Classification does not match subject.")
        if (self.kind == "Concept") != bool(self.concept_id) or (
            self.concept_id and self.concept.subject != self.subject
        ):
            raise ValidationError(
                "Only micro-concepts link to a stable concept in this subject."
            )
        if self.pk:
            old = type(self).objects.get(pk=self.pk)
            if any(
                getattr(old, f) != getattr(self, f)
                for f in (
                    "code",
                    "concept_id",
                    "kind",
                    "version_id",
                    "parent_id",
                    "subject",
                )
            ):
                raise ValidationError(
                    "Create a new syllabus version to change an identity or placement."
                )
            if not self.active and self.children.filter(active=True).exists():
                raise ValidationError("Archive active children first.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Dependency(Dated):
    version = m.ForeignKey(SyllabusVersion, on_delete=m.PROTECT, related_name="edges")
    source = m.ForeignKey(Concept, on_delete=m.PROTECT, related_name="outgoing")
    target = m.ForeignKey(Concept, on_delete=m.PROTECT, related_name="incoming")
    kind = m.CharField(
        max_length=20,
        choices=choices("Required|Recommended|Related|Cross-subject|Application"),
    )
    rationale = m.TextField()
    priority = m.PositiveSmallIntegerField(default=10)
    review = m.CharField(max_length=15, choices=choices(REVIEWS), default="Candidate")

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["version", "source", "target", "kind"], name="unique_dependency"
            ),
            m.CheckConstraint(
                condition=~m.Q(source=m.F("target")), name="distinct_endpoints"
            ),
        ]
        indexes = [m.Index(fields=["version", "kind", "review"])]

    def __str__(self):
        return f"{self.source_id} → {self.target_id} · {self.kind}"

    def clean(self):
        from .graph import Graph

        if not self.source_id or not self.target_id or not self.version_id:
            raise ValidationError("Choose version and both endpoints.")
        if self.source_id == self.target_id:
            raise ValidationError("Self dependency.")
        ids = set(
            SyllabusNode.objects.filter(
                version_id=self.version_id,
                active=True,
                concept_id__in=[self.source_id, self.target_id],
            ).values_list("concept_id", flat=True)
        )
        if len(ids) != 2:
            raise ValidationError(
                "Both endpoints need active placements in this version."
            )
        if self.kind == "Required" and self.review != "Rejected":
            Graph(
                [
                    (a, b)
                    for a, b in Dependency.objects.filter(
                        version_id=self.version_id, kind="Required"
                    )
                    .exclude(pk=self.pk)
                    .exclude(review="Rejected")
                    .values_list("source_id", "target_id")
                ]
                + [(self.source_id, self.target_id)]
            ).order()

    def save(self, *args, **kwargs):
        from django.db import transaction

        with transaction.atomic():
            SyllabusVersion.objects.select_for_update().get(pk=self.version_id)
            self.full_clean()
            super().save(*args, **kwargs)


class DiagnosticPolicy(m.Model):
    version = m.SlugField(unique=True)
    rules = m.JSONField(default=defaults, validators=[validate_rules])
    academic_ready = m.BooleanField(
        default=False,
        help_text="Enable Reviewed diagnostics only after academic sign-off. All content and mapping checks still apply.",
    )
    created = m.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.version == "pilot-1":
            raise ValidationError("The built-in pilot-1 identifier is reserved.")

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Create a new policy version.")
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.version


class DiagnosticSession(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="diagnostics")
    workspace = m.CharField(max_length=12, choices=choices("Demo|Reviewed"))
    syllabus = m.ForeignKey(SyllabusVersion, null=True, on_delete=m.PROTECT)
    config = m.JSONField()
    stage = m.PositiveSmallIntegerField(default=1)
    state = m.CharField(max_length=12, default="Running")
    stops = m.JSONField(default=list)
    started = m.DateTimeField(auto_now_add=True)
    paused = m.DateTimeField(null=True)
    ended = m.DateTimeField(null=True)
    snapshot = m.JSONField(default=dict)
    outdated = m.BooleanField(default=False)
    revision = m.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user"], condition=m.Q(ended=None), name="single_diagnostic"
            )
        ]
        indexes = [m.Index(fields=["user", "workspace", "-started"])]

    @property
    def title(self):
        from .diagnostic_policy import STAGES

        return STAGES[self.stage - 1]

    def __str__(self):
        return f"Diagnostic #{self.pk} · {self.workspace}"


class DiagnosticItem(m.Model):
    session = m.ForeignKey(DiagnosticSession, on_delete=m.CASCADE, related_name="items")
    attempt = m.OneToOneField(
        Attempt, on_delete=m.CASCADE, related_name="diagnostic_item"
    )
    stage = m.PositiveSmallIntegerField()
    position = m.PositiveSmallIntegerField()
    selection = m.JSONField()
    original = m.JSONField(default=dict)
    seconds = m.FloatField(default=0)
    changes = m.PositiveIntegerField(default=0)
    clock = m.DateTimeField(null=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["session", "position"], name="diagnostic_position"
            )
        ]
        ordering = ("position",)


class Enrollment(m.Model):
    user = m.ForeignKey(User, on_delete=m.CASCADE)
    workspace = m.CharField(max_length=12, choices=choices("Demo|Reviewed"))
    provider = m.CharField(max_length=100)
    category = m.CharField(
        max_length=20, choices=choices("Online|Offline|Recorded|Self-study|Custom")
    )
    batch = m.CharField(max_length=100)
    subjects = m.CharField(max_length=120, help_text="Comma-separated subjects")
    active = m.BooleanField(default=True)
    starts = m.DateField(null=True, blank=True)
    ends = m.DateField(null=True, blank=True)
    reference = m.URLField(blank=True)
    catch_up = m.BooleanField(
        default=True, help_text="Include reported missed classes in my study plan"
    )
    revision = m.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "workspace", "provider", "batch"],
                name="one_course_enrollment",
            )
        ]

    def __str__(self):
        return f"{self.provider} · {self.batch}"


class CoachingActivity(m.Model):
    enrollment = m.ForeignKey(
        Enrollment, on_delete=m.CASCADE, related_name="activities"
    )
    external = m.SlugField(max_length=90)
    title = m.CharField(max_length=150)
    subject = m.CharField(max_length=120)
    kind = m.CharField(
        max_length=16, choices=choices("Live|Recorded|Doubt|Test|Homework")
    )
    start = m.DateTimeField()
    end = m.DateTimeField()
    minutes = m.PositiveSmallIntegerField()
    chapter = m.CharField(max_length=150, blank=True)
    reference = m.URLField(blank=True)
    cancelled = m.BooleanField(default=False)
    origin = m.CharField(max_length=20)
    revision = m.PositiveIntegerField(default=1)
    progress = m.CharField(max_length=20, default="Scheduled")
    done = m.PositiveSmallIntegerField(default=0)
    caught_up = m.BooleanField(default=False)
    cycle = m.PositiveIntegerField(default=1)
    outcome = m.CharField(max_length=300, blank=True)
    result = m.JSONField(default=dict, blank=True)
    mapping = m.JSONField(default=dict, blank=True)
    syllabus = m.CharField(max_length=100, blank=True)
    reviewed = m.BooleanField(default=False)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["enrollment", "external"], name="one_coaching_occurrence"
            )
        ]
        indexes = [m.Index(fields=["enrollment", "start"])]
        permissions = [("review_coaching_mapping", "Review coaching concept links")]

    @property
    def state(self):
        return "Cancelled" if self.cancelled else self.progress


class CoachingLog(m.Model):
    enrollment = m.ForeignKey(Enrollment, on_delete=m.CASCADE)
    actor = m.ForeignKey(User, on_delete=m.SET_NULL, null=True, related_name="+")
    created = m.DateTimeField(auto_now_add=True)
    action = m.CharField(max_length=40)
    details = m.JSONField()

    class Meta:
        indexes = [m.Index(fields=["enrollment", "-created"])]


# ---------- Phase 7B: Auth, Onboarding, Confidence & Full-Syllabus Blueprint ----------


class AccountSecurity(m.Model):
    """Email identity, verification state, and policy consent — separate from Django auth username."""

    user = m.OneToOneField(User, on_delete=m.CASCADE, related_name="security")
    normalized_email = m.EmailField(unique=True, null=True, blank=True)
    email_verified = m.BooleanField(default=False)
    verified_at = m.DateTimeField(null=True, blank=True)
    last_verification_sent = m.DateTimeField(null=True, blank=True)
    terms_accepted_at = m.DateTimeField(null=True, blank=True)
    privacy_accepted_at = m.DateTimeField(null=True, blank=True)
    preview_enabled = m.BooleanField(default=False)
    preview_granted_at = m.DateTimeField(null=True, blank=True)
    preview_granted_by = m.ForeignKey(
        User, on_delete=m.SET_NULL, null=True, blank=True, related_name="+"
    )
    created = m.DateTimeField(auto_now_add=True)
    updated = m.DateTimeField(auto_now=True)


class EmailToken(m.Model):
    """Single-use expiring SHA-256 hashed token for email verification and password reset."""

    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="email_tokens")
    purpose = m.CharField(max_length=16, choices=choices("verify|reset"))
    token_hash = m.CharField(max_length=64, unique=True)
    expires_at = m.DateTimeField()
    used_at = m.DateTimeField(null=True, blank=True)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [m.Index(fields=["user", "purpose", "-created"])]


class RegistrationInvite(m.Model):
    """Admin-issued private registration invite (never grants staff/reviewer roles)."""

    code_hash = m.CharField(max_length=64, unique=True)
    label = m.CharField(max_length=100, blank=True)
    allowed_email = m.EmailField(blank=True)
    created_by = m.ForeignKey(User, on_delete=m.SET_NULL, null=True, related_name="+")
    used_by = m.ForeignKey(
        User, on_delete=m.SET_NULL, null=True, blank=True, related_name="+"
    )
    used_at = m.DateTimeField(null=True, blank=True)
    expires_at = m.DateTimeField()
    revoked = m.BooleanField(default=False)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [m.Index(fields=["revoked", "expires_at"])]


class StudentOnboarding(m.Model):
    """Persistent 9-step onboarding state; existing users are never forced to restart."""

    user = m.OneToOneField(User, on_delete=m.CASCADE, related_name="onboarding")
    current_step = m.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(9)]
    )
    completed_steps = m.JSONField(default=list)
    full_name = m.CharField(max_length=120, blank=True)
    age_band = m.CharField(max_length=24, blank=True)
    class_status = m.CharField(
        max_length=24,
        blank=True,
        choices=choices("Class 11|Class 12|Dropper|Other"),
    )
    preparation_mode = m.CharField(
        max_length=24,
        blank=True,
        choices=choices("Self-study|Coaching|Hybrid"),
    )
    prep_history = m.CharField(max_length=300, blank=True)
    previous_exam_result = m.CharField(max_length=120, blank=True)
    previous_attempts_count = m.PositiveSmallIntegerField(default=0)
    resources = m.TextField(blank=True, max_length=800)
    difficulties = m.TextField(blank=True, max_length=800)
    weekly_days = m.PositiveSmallIntegerField(
        default=6, validators=[MinValueValidator(1), MaxValueValidator(7)]
    )
    preferred_study_period = m.CharField(max_length=24, blank=True)
    rest_days = m.CharField(max_length=60, blank=True)
    completed_syllabus = m.TextField(blank=True, max_length=1500)
    confidence_confirmed_at = m.DateTimeField(null=True, blank=True)
    baseline_session = m.ForeignKey(
        DiagnosticSession, on_delete=m.SET_NULL, null=True, blank=True, related_name="+"
    )
    provisional_exam_date = m.DateField(null=True, blank=True)
    target_score_confirmed_at = m.DateTimeField(null=True, blank=True)
    selected_capacity_hours = m.FloatField(null=True, blank=True)
    capacity_confirmed_at = m.DateTimeField(null=True, blank=True)
    roadmap_confirmed_at = m.DateTimeField(null=True, blank=True)
    dismissed_for_legacy = m.BooleanField(default=False)
    updated = m.DateTimeField(auto_now=True)


class ChapterConfidence(m.Model):
    """Subjective student-reported chapter confidence — strictly separate from academic mastery."""

    STATUS_CHOICES = (
        ("unanswered", "Unanswered"),
        ("not_studied", "Not studied"),
        ("unsure", "Unsure"),
        ("rated", "Rated"),
    )
    STUDY_CHOICES = (
        ("not_started", "Not studied yet"),
        ("forgotten", "Studied but forgotten"),
        ("studying", "Currently studying"),
        ("partial", "Partially studied"),
        ("revising", "Completed, needs revision"),
        ("completed", "Completed"),
    )

    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="chapter_confidences")
    syllabus = m.ForeignKey(
        SyllabusVersion, on_delete=m.CASCADE, related_name="chapter_confidences"
    )
    node = m.ForeignKey(
        SyllabusNode, on_delete=m.CASCADE, related_name="confidence_ratings"
    )
    status = m.CharField(max_length=16, choices=STATUS_CHOICES, default="unanswered")
    # NULL means unanswered / not_studied / unsure — NEVER silently stored as 0%!
    confidence = m.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    study_state = m.CharField(
        max_length=16, choices=STUDY_CHOICES, default="not_started"
    )
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "syllabus", "node"], name="unique_chapter_confidence"
            ),
            m.CheckConstraint(
                condition=m.Q(confidence__isnull=True)
                | (m.Q(confidence__gte=0) & m.Q(confidence__lte=100)),
                name="chapter_confidence_bounds",
            ),
        ]
        indexes = [m.Index(fields=["user", "syllabus", "status"])]

    def clean(self):
        if self.status == "rated" and self.confidence is None:
            raise ValidationError(
                {"confidence": "Explicit 0-100 value required when status is rated."}
            )
        if self.status != "rated" and self.confidence is not None:
            raise ValidationError(
                {
                    "confidence": "Non-rated chapters must keep confidence empty (not zero)."
                }
            )


class DiagnosticBlueprint(m.Model):
    """Versioned full-syllabus adaptive diagnostic blueprint tied to a canonical syllabus."""

    version = m.SlugField(unique=True)
    syllabus = m.ForeignKey(
        SyllabusVersion,
        on_delete=m.PROTECT,
        null=True,
        blank=True,
        related_name="blueprints",
    )
    label = m.CharField(max_length=120, default="Provisional Engineering Blueprint")
    academic_ready = m.BooleanField(default=False)
    config = m.JSONField(default=dict)
    created = m.DateTimeField(auto_now_add=True)


class PreviousNeetAttempt(m.Model):
    """Owner-scoped historical NEET examination attempt history (optional, unknown values allowed)."""

    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="previous_neet_attempts")
    attempt_number = m.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    exam_year = m.PositiveSmallIntegerField(
        validators=[MinValueValidator(2005), MaxValueValidator(2030)]
    )
    total_marks = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(720)]
    )
    physics_marks = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(180)]
    )
    chemistry_marks = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(180)]
    )
    biology_marks = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(360)]
    )
    rank = m.PositiveIntegerField(null=True, blank=True)
    preparation_context = m.CharField(max_length=240, blank=True)
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["user", "attempt_number"],
                name="unique_previous_neet_attempt_num",
            )
        ]
        ordering = ["attempt_number"]


class BaselineReportSnapshot(m.Model):
    """Versioned snapshot of the student's analytical baseline report (no fake data)."""

    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="baseline_snapshots")
    workspace = m.CharField(max_length=20)
    syllabus = m.ForeignKey(
        SyllabusVersion, on_delete=m.SET_NULL, null=True, blank=True, related_name="+"
    )
    version = m.PositiveIntegerField(default=1)
    created = m.DateTimeField(auto_now_add=True)
    summary = m.JSONField(default=dict)
    chapters = m.JSONField(default=list)
    calibration = m.JSONField(default=dict)
    historical_context = m.JSONField(default=dict)

    class Meta:
        indexes = [m.Index(fields=["user", "workspace", "-version"])]
        ordering = ["-version", "-created"]


class MockBlueprint(m.Model):
    """Versioned persistent blueprint for timed mocks, chapter tests and historical papers."""

    MODE_CHOICES = (
        ("full", "Full Syllabus Mock"),
        ("subject", "Subject Mock"),
        ("chapter", "Chapter Test"),
        ("weak", "Weak-Concept Test"),
        ("custom", "Custom Practice Test"),
        ("historical", "Historical Paper"),
    )

    code = m.SlugField(max_length=64, unique=True)
    label = m.CharField(max_length=160)
    mode_kind = m.CharField(max_length=20, choices=MODE_CHOICES, default="full")
    duration_minutes = m.PositiveSmallIntegerField(
        default=180, validators=[MinValueValidator(1), MaxValueValidator(360)]
    )
    marking = m.JSONField(default=dict)
    subject_quotas = m.JSONField(default=dict)
    total_questions = m.PositiveSmallIntegerField(default=180)
    provisional_rules = m.BooleanField(default=True)
    rule_source_note = m.CharField(max_length=320, blank=True)
    is_historical = m.BooleanField(default=False)
    created = m.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} ({self.total_questions} Q · {self.duration_minutes} min)"


class MockExamSession(m.Model):
    """Owner-scoped, workspace-isolated persistent timed mock examination session."""

    STATE_CHOICES = (
        ("Running", "Running"),
        ("Submitted", "Submitted"),
        ("Expired", "Expired"),
    )

    public_id = m.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = m.ForeignKey(User, on_delete=m.CASCADE, related_name="mock_exam_sessions")
    workspace = m.CharField(max_length=16)
    blueprint = m.ForeignKey(
        MockBlueprint, on_delete=m.PROTECT, related_name="sessions"
    )
    mode_kind = m.CharField(
        max_length=20, choices=MockBlueprint.MODE_CHOICES, default="full"
    )
    title = m.CharField(max_length=160)
    subject_filter = m.CharField(max_length=24, blank=True)
    chapter_filter = m.CharField(max_length=140, blank=True)
    state = m.CharField(max_length=16, choices=STATE_CHOICES, default="Running")
    provisional_rules = m.BooleanField(default=True)
    is_historical = m.BooleanField(default=False)
    historical_session_id = m.CharField(max_length=64, blank=True)
    strict_timed = m.BooleanField(default=True)
    marking_snapshot = m.JSONField(default=dict)
    duration_minutes = m.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(360)]
    )
    started_at = m.DateTimeField()
    expires_at = m.DateTimeField()
    submitted_at = m.DateTimeField(null=True, blank=True)
    submission_reason = m.CharField(max_length=32, blank=True)
    current_position = m.PositiveSmallIntegerField(default=1)
    subject_seconds = m.JSONField(default=dict)
    result_snapshot = m.JSONField(default=dict)
    concept_findings = m.JSONField(default=list)
    recommendations = m.JSONField(default=list)
    shortfalls = m.JSONField(default=dict)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            m.Index(fields=["user", "workspace", "-started_at"]),
            m.Index(fields=["state", "expires_at"]),
        ]
        constraints = [
            m.CheckConstraint(
                condition=m.Q(duration_minutes__gte=1),
                name="mock_session_positive_duration",
            )
        ]
        ordering = ["-started_at", "-pk"]


class MockExamItem(m.Model):
    """Frozen question snapshot preserving historical evaluation reproducibility."""

    session = m.ForeignKey(
        MockExamSession, on_delete=m.CASCADE, related_name="items"
    )
    position = m.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    question = m.ForeignKey(
        Question, on_delete=m.PROTECT, related_name="mock_items"
    )
    family_snapshot = m.CharField(max_length=120)
    subject_snapshot = m.CharField(max_length=24)
    chapter_snapshot = m.CharField(max_length=140)
    concept_code_snapshot = m.CharField(max_length=64)
    difficulty_snapshot = m.CharField(max_length=20, blank=True)
    kind_snapshot = m.CharField(max_length=40, blank=True)
    stem_snapshot = m.TextField()
    options_snapshot = m.JSONField(default=list)
    option_order = m.JSONField(default=list)
    key_snapshot = m.PositiveSmallIntegerField(validators=[MaxValueValidator(3)])
    accepted_keys_snapshot = m.JSONField(default=list)
    dropped_snapshot = m.BooleanField(default=False)
    explanation_snapshot = m.TextField(blank=True)
    diagram_snapshot = m.TextField(blank=True)
    was_previously_exposed = m.BooleanField(default=False)
    provenance_snapshot = m.JSONField(default=dict)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["session", "position"], name="unique_mock_item_pos"
            ),
            m.UniqueConstraint(
                fields=["session", "question"], name="unique_mock_item_question"
            ),
            m.UniqueConstraint(
                fields=["session", "family_snapshot"], name="unique_mock_item_family"
            ),
        ]
        indexes = [m.Index(fields=["session", "subject_snapshot", "position"])]
        ordering = ["position"]


class MockExamResponse(m.Model):
    """Per-item student response, review state, time and confidence tracking."""

    item = m.OneToOneField(
        MockExamItem, on_delete=m.CASCADE, related_name="response"
    )
    selected_display = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(3)]
    )
    selected_canonical = m.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(3)]
    )
    marked_for_review = m.BooleanField(default=False)
    confidence = m.CharField(max_length=24, blank=True)
    seconds_spent = m.PositiveIntegerField(default=0)
    outcome = m.CharField(max_length=16, blank=True)
    marks_awarded = m.SmallIntegerField(null=True, blank=True)
    saved_at = m.DateTimeField(auto_now=True)
