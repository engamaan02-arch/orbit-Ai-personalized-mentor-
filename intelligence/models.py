from django.conf import settings
from django.db import models as m
from django.utils.timezone import now

USER = settings.AUTH_USER_MODEL


class Gate(m.Model):
    """Single serialization point for short reservations and circuit updates."""

    circuits = m.JSONField(default=dict)


class Usage(m.Model):
    owner = m.ForeignKey(USER, on_delete=m.CASCADE, related_name="+")
    created = m.DateTimeField(default=now, db_index=True)
    provider = m.CharField(max_length=60)
    model = m.CharField(max_length=140)
    purpose = m.CharField(max_length=35)
    workspace = m.CharField(max_length=12)
    policy = m.CharField(max_length=60)
    retry = m.PositiveSmallIntegerField(default=0)
    status = m.CharField(max_length=32, default="reserved")
    cached = m.BooleanField(default=False)
    charged = m.BooleanField(default=False)
    alert = m.BooleanField(default=False)
    estimated_input = m.PositiveIntegerField(default=0)
    estimated_output = m.PositiveIntegerField(default=0)
    reported_input = m.PositiveIntegerField(null=True)
    reported_output = m.PositiveIntegerField(null=True)
    latency_ms = m.PositiveIntegerField(default=0)
    cost_inr = m.DecimalField(max_digits=10, decimal_places=5, null=True)

    class Meta:
        indexes = [
            m.Index(fields=["owner", "created"]),
            m.Index(fields=["provider", "model", "created"]),
        ]


class Document(m.Model):
    workspace = m.CharField(max_length=12)
    source = m.ForeignKey("study.AcademicSource", on_delete=m.PROTECT)
    code = m.SlugField(max_length=80)
    version = m.PositiveIntegerField()
    title = m.CharField(max_length=180)
    concept = m.ForeignKey("study.Concept", on_delete=m.PROTECT)
    subject = m.CharField(max_length=40)
    topic = m.CharField(max_length=120)
    resource = m.ForeignKey("study.SyllabusNode", null=True, on_delete=m.PROTECT)
    provenance = m.JSONField()
    digest = m.CharField(max_length=64)
    policy = m.CharField(max_length=60)
    state = m.CharField(max_length=18)
    current = m.BooleanField(default=True)
    error = m.CharField(max_length=60, blank=True)
    uploader = m.ForeignKey(USER, on_delete=m.PROTECT, related_name="+")
    created = m.DateTimeField(default=now)
    expires = m.DateTimeField(null=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["source", "code", "version"], name="ai_document_version"
            ),
            m.UniqueConstraint(
                fields=["source", "code"],
                condition=m.Q(current=True),
                name="ai_current_edition",
            ),
        ]
        indexes = [m.Index(fields=["workspace", "current", "state", "concept"])]
        permissions = [("review_document", "Independently review learning documents")]


class Decision(m.Model):
    document = m.ForeignKey(Document, on_delete=m.PROTECT)
    actor = m.ForeignKey(USER, on_delete=m.PROTECT)
    state = m.CharField(max_length=18)
    reason = m.CharField(max_length=400)
    at = m.DateTimeField(default=now)


class Chunk(m.Model):
    document = m.ForeignKey(Document, on_delete=m.CASCADE, related_name="chunks")
    position = m.PositiveIntegerField()
    page = m.PositiveIntegerField(null=True)
    headings = m.JSONField(default=list)
    text = m.TextField()
    digest = m.CharField(max_length=64)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["document", "position"], name="ai_chunk_order")
        ]


class Embedding(m.Model):
    chunk = m.ForeignKey(Chunk, on_delete=m.CASCADE, related_name="vectors")
    model = m.CharField(max_length=140)
    digest = m.CharField(max_length=64)
    dimensions = m.PositiveIntegerField()
    vector = m.JSONField()
    created = m.DateTimeField(default=now)

    class Meta:
        constraints = [
            m.UniqueConstraint(fields=["chunk", "model"], name="ai_one_chunk_vector")
        ]
        indexes = [m.Index(fields=["model", "digest"])]


def _choices(words):
    return [(w, w) for w in words.split("|")]


class MentorPreference(m.Model):
    """Owner-scoped tutoring defaults. Separate from verified mastery."""

    owner = m.OneToOneField(USER, on_delete=m.CASCADE, related_name="mentor_pref")
    language = m.CharField(
        max_length=12, choices=_choices("English|Hindi|Hinglish"), default="Hinglish"
    )
    difficulty = m.CharField(
        max_length=16,
        choices=_choices("Foundational|Standard|Exam"),
        default="Standard",
    )
    hint_style = m.CharField(
        max_length=12, choices=_choices("Socratic|Direct"), default="Socratic"
    )
    memory_enabled = m.BooleanField(default=True)
    updated = m.DateTimeField(auto_now=True)


class MentorSession(m.Model):
    """One isolated tutoring thread. Never stores verified academic grades."""

    owner = m.ForeignKey(USER, on_delete=m.CASCADE, related_name="mentor_sessions")
    workspace = m.CharField(max_length=12, choices=_choices("Demo|Reviewed"))
    concept = m.ForeignKey(
        "study.Concept",
        null=True,
        blank=True,
        on_delete=m.PROTECT,
        related_name="mentor_sessions",
    )
    mode = m.SlugField(max_length=32, default="learn_basics")
    syllabus_version = m.SlugField(max_length=50, blank=True)
    title = m.CharField(max_length=120, default="New tutoring session")
    status = m.CharField(
        max_length=12, choices=_choices("active|archived|deleted"), default="active"
    )
    memory_revision = m.PositiveIntegerField(default=1)
    created = m.DateTimeField(default=now)
    updated = m.DateTimeField(auto_now=True)
    expires = m.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            m.Index(fields=["owner", "workspace", "status", "-updated"]),
        ]


class MentorTurn(m.Model):
    """Ordered conversation turn. Explicitly separated from academic evidence."""

    session = m.ForeignKey(MentorSession, on_delete=m.CASCADE, related_name="turns")
    position = m.PositiveIntegerField()
    role = m.CharField(max_length=16, choices=_choices("student|mentor|system_notice"))
    mode = m.SlugField(max_length=32, default="learn_basics")
    language = m.CharField(
        max_length=12, choices=_choices("English|Hindi|Hinglish"), default="Hinglish"
    )
    content = m.TextField()
    request_id = m.CharField(max_length=64, null=True, blank=True)
    payload = m.JSONField(default=dict, blank=True)
    citations = m.JSONField(default=list, blank=True)
    context_fingerprint = m.CharField(max_length=64, blank=True)
    proposal = m.JSONField(default=list, blank=True)
    status = m.CharField(max_length=32, default="ok")
    usage = m.ForeignKey(
        Usage, null=True, blank=True, on_delete=m.SET_NULL, related_name="+"
    )
    model_identity = m.CharField(max_length=140, blank=True)
    evidence_flag = m.BooleanField(default=False)
    redacted = m.BooleanField(default=False)
    created = m.DateTimeField(default=now)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["session", "position"], name="mentor_turn_order"
            ),
            m.UniqueConstraint(
                fields=["session", "request_id"],
                condition=m.Q(request_id__isnull=False),
                name="mentor_turn_idempotent",
            ),
        ]
        ordering = ("position",)


class MentorSummary(m.Model):
    """Editable rolling summary. Always tagged as unverified memory on read."""

    session = m.OneToOneField(
        MentorSession, on_delete=m.CASCADE, related_name="summary"
    )
    text = m.TextField(blank=True)
    concept_codes = m.JSONField(default=list, blank=True)
    source_turn_max = m.PositiveIntegerField(default=0)
    user_edited = m.BooleanField(default=False)
    updated = m.DateTimeField(auto_now=True)


class MentorMemoryNote(m.Model):
    """Explicit student-controlled tutoring note. Never alters study.mastery."""

    owner = m.ForeignKey(USER, on_delete=m.CASCADE, related_name="mentor_notes")
    workspace = m.CharField(max_length=12, choices=_choices("Demo|Reviewed"))
    concept = m.ForeignKey(
        "study.Concept",
        null=True,
        blank=True,
        on_delete=m.PROTECT,
        related_name="+",
    )
    kind = m.CharField(
        max_length=20,
        choices=_choices("preference|confusion_note|goal_note"),
        default="preference",
    )
    text = m.CharField(max_length=500)
    active = m.BooleanField(default=True)
    created = m.DateTimeField(default=now)
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            m.Index(fields=["owner", "workspace", "active"]),
        ]


class MentorFeedback(m.Model):
    """Lightweight evaluation feedback. Never changes grades or mastery."""

    turn = m.OneToOneField(MentorTurn, on_delete=m.CASCADE, related_name="feedback")
    rating = m.CharField(
        max_length=16, choices=_choices("helpful|unclear|wrong|unsafe")
    )
    difficulty = m.CharField(
        max_length=16,
        blank=True,
        choices=_choices("too_easy|just_right|too_hard"),
    )
    note = m.CharField(max_length=300, blank=True)
    reviewed = m.BooleanField(default=False)
    created = m.DateTimeField(auto_now_add=True)


class GenerationRequest(m.Model):
    """Staff-only request for offline/controlled question candidate generation."""

    owner = m.ForeignKey(USER, on_delete=m.PROTECT, related_name="qi_requests")
    workspace = m.CharField(max_length=12, choices=_choices("Demo|Reviewed"))
    subject = m.CharField(max_length=20, choices=_choices("Physics|Chemistry|Biology"))
    concept = m.ForeignKey(
        "study.Concept", on_delete=m.PROTECT, related_name="qi_requests"
    )
    syllabus_version = m.SlugField(max_length=50, blank=True)
    learning_objective = m.CharField(max_length=240)
    difficulty = m.CharField(
        max_length=12, choices=_choices("Easy|Medium|Hard|Unknown"), default="Unknown"
    )
    question_type = m.CharField(
        max_length=20, choices=_choices("Single MCQ"), default="Single MCQ"
    )
    teaching_purpose = m.CharField(max_length=80, default="Conceptual")
    assessment_purpose = m.CharField(
        max_length=20,
        choices=_choices(
            "Diagnostic|Guided|Retest|Retention|Practice|Sectional|Mock|Simulation"
        ),
        default="Practice",
    )
    requested_count = m.PositiveSmallIntegerField(default=1)
    source_scope = m.ForeignKey(
        "study.AcademicSource", null=True, blank=True, on_delete=m.PROTECT
    )
    strategy = m.SlugField(max_length=32, default="foundational")
    provider_eligibility = m.CharField(max_length=32, default="offline_only")
    request_id = m.CharField(max_length=64, unique=True)
    policy_version = m.CharField(max_length=32, default="qgen-v1")
    state = m.CharField(
        max_length=20,
        choices=_choices("Requested|Generated|Blocked|Insufficient|Failed|Completed"),
        default="Requested",
    )
    error_code = m.CharField(max_length=60, blank=True)
    created = m.DateTimeField(default=now)
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        indexes = [m.Index(fields=["workspace", "state", "-created"])]


class QuestionCandidate(m.Model):
    """Unapproved candidate draft. Never enters student assessment pools directly."""

    request = m.ForeignKey(
        GenerationRequest, on_delete=m.CASCADE, related_name="candidates"
    )
    code = m.SlugField(max_length=80)
    revision = m.PositiveIntegerField(default=1)
    parent = m.ForeignKey(
        "self", null=True, blank=True, on_delete=m.PROTECT, related_name="revisions"
    )
    workspace = m.CharField(max_length=12, choices=_choices("Demo|Reviewed"))
    subject = m.CharField(max_length=20, choices=_choices("Physics|Chemistry|Biology"))
    concept = m.ForeignKey(
        "study.Concept", on_delete=m.PROTECT, related_name="qi_candidates"
    )
    syllabus_version = m.SlugField(max_length=50, blank=True)
    learning_objective = m.CharField(max_length=240)
    stem = m.TextField()
    options = m.JSONField()
    key = m.PositiveSmallIntegerField()
    explanation = m.TextField()
    steps = m.JSONField(default=list, blank=True)
    difficulty = m.CharField(
        max_length=12, choices=_choices("Easy|Medium|Hard|Unknown"), default="Unknown"
    )
    difficulty_rationale = m.TextField(blank=True)
    difficulty_calibrated = m.BooleanField(default=False, editable=False)
    misconception_tags = m.JSONField(default=list, blank=True)
    prerequisite_tags = m.JSONField(default=list, blank=True)
    family = m.SlugField(max_length=80)
    purpose = m.CharField(max_length=20, default="Practice")
    strategy = m.SlugField(max_length=32, default="foundational")
    source_citations = m.JSONField(default=list, blank=True)
    provenance = m.JSONField(default=dict, blank=True)
    screening_status = m.CharField(
        max_length=20,
        choices=_choices("Pending|Passed|Warnings|Failed"),
        default="Pending",
    )
    screening_findings = m.JSONField(default=list, blank=True)
    review_status = m.CharField(
        max_length=24,
        choices=_choices(
            "Pending|Revision requested|Rejected|Eligible for import|Imported pending"
        ),
        default="Pending",
    )
    reviewer = m.ForeignKey(
        USER, null=True, blank=True, on_delete=m.PROTECT, related_name="+"
    )
    reviewer_notes = m.TextField(blank=True)
    fingerprint = m.CharField(max_length=64, db_index=True, default="")
    shape = m.CharField(max_length=64, db_index=True, default="")
    imported_batch = m.ForeignKey(
        "study.ImportBatch", null=True, blank=True, on_delete=m.SET_NULL
    )
    imported_question = m.ForeignKey(
        "study.Question", null=True, blank=True, on_delete=m.SET_NULL
    )
    created = m.DateTimeField(default=now)
    updated = m.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            m.UniqueConstraint(
                fields=["code", "revision"], name="qi_candidate_revision"
            )
        ]
        indexes = [
            m.Index(fields=["workspace", "review_status", "screening_status"]),
            m.Index(fields=["family", "concept"]),
        ]
        permissions = [
            ("review_candidate", "Review question candidates and hand off to import")
        ]


class CandidateReviewEvent(m.Model):
    """Immutable audit log for QuestionCandidate screening, revision and review."""

    candidate = m.ForeignKey(
        QuestionCandidate, on_delete=m.CASCADE, related_name="events"
    )
    actor = m.ForeignKey(USER, on_delete=m.PROTECT, related_name="+")
    action = m.CharField(max_length=40)
    notes = m.TextField(blank=True)
    details = m.JSONField(default=dict, blank=True)
    created = m.DateTimeField(default=now)
