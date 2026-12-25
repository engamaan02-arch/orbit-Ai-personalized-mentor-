import uuid

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models as m
from django.utils.timezone import localdate


def choices(words):
    return [(w, w) for w in words.split("|")]


class Profile(m.Model):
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
        "Previous attempts, syllabus coverage, strengths and gaps", blank=True
    )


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


class Attempt(m.Model):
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
        choices=choices("Fully confident|Partially confident|Guess|I don't know"),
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
                fields=["user"], condition=m.Q(submitted=None), name="single_active"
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
