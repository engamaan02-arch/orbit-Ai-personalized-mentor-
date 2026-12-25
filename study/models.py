from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator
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


class Question(m.Model):
    shuffle_safe = m.BooleanField(
        default=False, help_text="Only enable for options independent of position."
    )
    concept = m.ForeignKey(Concept, on_delete=m.PROTECT)
    family = m.SlugField()
    version = m.PositiveIntegerField(default=1)
    purpose = m.CharField(
        max_length=20, choices=choices("Diagnostic|Guided|Retest|Retention")
    )
    state = m.CharField(
        max_length=20,
        choices=choices("Draft|Pending|Approved|Rejected|Disputed|Archived|Demo"),
        default="Draft",
    )
    source = m.CharField(max_length=200)
    reviewer = m.CharField(max_length=100, blank=True)
    stem = m.TextField(unique=True)
    options = m.JSONField()
    key = m.PositiveSmallIntegerField(validators=[MaxValueValidator(3)])
    explanation = m.TextField()

    def clean(self):
        o = self.options
        if (
            not isinstance(o, list)
            or len(o) != 4
            or any(not isinstance(x, str) or not x.strip() for x in o)
            or len({x.strip().casefold() for x in o}) != 4
        ):
            raise ValidationError("Provide four distinct text options.")
        if self.state == "Approved" and not self.reviewer.strip():
            raise ValidationError("Reviewer required.")

    def save(self, *args, **kwargs):
        if self.pk and self.attempt_set.exists():
            raise ValidationError("Delivered content is frozen.")
        self.full_clean()
        super().save(*args, **kwargs)


def original_order():
    return [0, 1, 2, 3]


class Attempt(m.Model):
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
        return self.question.options[self.question.key]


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
