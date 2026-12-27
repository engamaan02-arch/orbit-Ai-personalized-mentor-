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
