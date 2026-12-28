"""Strict response, citation, privacy and assessment-integrity validators."""

import re

from study.content import RESERVED
from study.models import Attempt, Question
from study.validation import digest, normalize

from .documents import scope_docs
from .mentor_modes import PROPOSAL_TYPES, RESPONSE_KEYS, ModeSpec
from .providers import Failure
from .retrieval import unsafe

HTML_SCRIPT_RE = re.compile(
    r"<\s*(script|iframe|object|embed|style|svg|img)|javascript\s*:|on[a-z]+\s*=",
    re.I,
)
KEY_LEAK_RE = re.compile(
    r"(?i)\b(?:answer\s*key|correct\s*(?:option|answer))\s*(?:is|[:=])\s*\(?[a-d]\)?\b"
)
MASTERY_CLAIM_RE = re.compile(
    r"(?i)\b(?:you\s+have\s+mastered|mastery\s+confirmed|100%\s+mastered|guaranteed\s+(?:score|selection))\b"
)

ALLOWED_PROPOSAL_URLS = {
    "open_map": "/map/",
    "open_learning": "/learning/",
    "open_planner": "/planner/",
    "open_review": "/review/",
    "open_practice": "/practice/",
    "open_diagnostics": "/diagnostics/",
}

# Deterministic premise-check patterns (heuristic only, never replaces academic review).
PREMISE_PATTERNS = (
    (
        re.compile(
            r"current\s+(?:decreases?|falls?|drops?)\s+(?:when|if)\s+voltage\s+(?:doubles?|increases?)",
            re.I,
        ),
        "at constant resistance, current increases proportionally with voltage",
        "At constant resistance (Ohm's law, I = V / R), current increases proportionally when voltage increases — it does not decrease.",
    ),
    (
        re.compile(
            r"resistance\s+increases?\s+(?:when|if)\s+current\s+(?:doubles?|increases?)\s+.*ohmic",
            re.I,
        ),
        "resistance stays constant",
        "For an ohmic conductor at constant temperature, resistance stays constant; changing voltage changes current.",
    ),
    (
        re.compile(
            r"(?:velocity|speed)\s+decreases?\s+.*constant\s+positive\s+acceleration",
            re.I,
        ),
        "acceleration in the direction of motion",
        "With positive acceleration in the direction of motion, velocity increases rather than decreases.",
    ),
)


def check_assessment_guard(user, workspace: str, mode_spec: ModeSpec):
    """Hard-block mentor replies during any open/paused assessment or diagnostic."""
    if workspace not in ("Demo", "Reviewed"):
        raise Failure("denied")
    open_attempts = Attempt.objects.filter(user=user, submitted=None)
    open_diag = user.diagnostics.filter(ended=None).exists()
    if open_diag:
        raise Failure("assessment")
    if open_attempts.exists():
        if mode_spec.allows_guided_only:
            # Even in hint mode, allow ONLY a Guided practice attempt — never independent/diagnostic.
            has_non_guided = open_attempts.exclude(question__purpose="Guided").exists()
            if has_non_guided:
                raise Failure("assessment")
        else:
            raise Failure("assessment")


def check_answer_leak(user, workspace: str, query: str, response_text: str = ""):
    """Block leaks of reserved/held-out or unexposed question bank answers."""
    if KEY_LEAK_RE.search(response_text or ""):
        raise Failure("answer_leak")
    norm_query = normalize(query or "")
    if not norm_query:
        return
    q_shape = digest(re.sub(r"\d+(?:\.\d+)?", "#", norm_query))
    # Never solve or expose answers for reserved (Mock/Simulation/Sectional) items.
    if Question.objects.filter(RESERVED, shape=q_shape).exists():
        raise Failure("assessment")
    if Question.objects.filter(RESERVED, fingerprint=digest(norm_query)).exists():
        raise Failure("assessment")
    # Also check open unsubmitted attempts for stem similarity.
    for att in Attempt.objects.filter(user=user, submitted=None).select_related(
        "question"
    ):
        stem_norm = normalize(att.question.stem)
        if stem_norm and (stem_norm[:40] in norm_query or norm_query[:40] in stem_norm):
            raise Failure("assessment")


def detect_false_premise(query: str, passages: list[str]) -> str | None:
    """Return a cautious premise-correction note when a known false relation appears."""
    joined = " ".join(passages).casefold()
    for pattern, anchor, correction in PREMISE_PATTERNS:
        if pattern.search(query or "") and anchor in joined:
            return correction
    return None


def validate_proposals(proposals, mode_spec: ModeSpec, concept_code=None) -> list[dict]:
    """Allow only static, owner-safe Orbit links. Never arbitrary URLs or actions."""
    if not isinstance(proposals, list):
        raise Failure("malformed")
    clean = []
    for item in proposals[:4]:
        if not isinstance(item, dict) or set(item) - {"type", "label", "url"}:
            raise Failure("malformed")
        kind = item.get("type")
        if kind not in PROPOSAL_TYPES or kind not in mode_spec.allowed_proposals:
            raise Failure("unsupported")
        expected_url = ALLOWED_PROPOSAL_URLS[kind]
        url = item.get("url") or expected_url
        if not isinstance(url, str) or not url.startswith(expected_url):
            raise Failure("unsupported")
        # Allow only safe slug suffix for /learning/<code>/
        if url != expected_url:
            suffix = url[len(expected_url) :].strip("/")
            if kind != "open_learning" or not re.fullmatch(
                r"[a-zA-Z0-9_-]{1,64}", suffix
            ):
                raise Failure("unsupported")
        label = str(item.get("label") or "").strip()[:120]
        if not label or unsafe(label) or HTML_SCRIPT_RE.search(label):
            raise Failure("unsafe")
        clean.append({"type": kind, "label": label, "url": url})
    return clean


def validate_mentor_response(
    result: dict,
    mode_spec: ModeSpec,
    chunks_by_id: dict,
    user,
    workspace: str,
    context_local: dict,
) -> dict:
    """Strict pre-persistence and pre-display validator for Mentor responses."""
    if not isinstance(result, dict) or set(result) != RESPONSE_KEYS:
        raise Failure("schema")
    if result["mode"] != mode_spec.key:
        raise Failure("schema")
    explanation = result["explanation"]
    if (
        not isinstance(explanation, str)
        or not explanation.strip()
        or len(explanation) > 4000
    ):
        raise Failure("malformed")
    if HTML_SCRIPT_RE.search(explanation) or unsafe(explanation):
        raise Failure("unsafe")
    if KEY_LEAK_RE.search(explanation):
        raise Failure("answer_leak")
    # Block false mastery claims unless backed by verified sufficient state.
    mastery_ok = bool((context_local.get("mastery") or {}).get("sufficient"))
    if not mastery_ok and MASTERY_CLAIM_RE.search(explanation):
        raise Failure("unsupported")
    for list_field in ("key_concepts", "guided_steps"):
        val = result[list_field]
        if not isinstance(val, list) or len(val) > 8:
            raise Failure("schema")
        for entry in val:
            if (
                not isinstance(entry, str)
                or len(entry) > 500
                or HTML_SCRIPT_RE.search(entry)
                or unsafe(entry)
                or KEY_LEAK_RE.search(entry)
            ):
                raise Failure("unsafe")
    for text_field in ("hint", "follow_up", "uncertainty"):
        val = result[text_field]
        if not isinstance(val, str) or len(val) > 600:
            raise Failure("schema")
        if HTML_SCRIPT_RE.search(val) or unsafe(val) or KEY_LEAK_RE.search(val):
            raise Failure("unsafe")
    # Verify every citation against live authorized chunks in this workspace.
    citations = result["citations"]
    if not isinstance(citations, list):
        raise Failure("citation")
    if mode_spec.requires_evidence and not citations:
        raise Failure("insufficient")
    if bool(result["evidence_available"]) != bool(citations):
        raise Failure("schema")
    live_citations = []
    for ref in citations:
        if not isinstance(ref, dict):
            raise Failure("citation")
        cid = str(ref.get("id", ""))
        chunk = chunks_by_id.get(cid)
        if not chunk:
            raise Failure("citation")
        if not scope_docs(workspace, pk=chunk.document_id):
            raise Failure("changed")
        doc = chunk.document
        if ref.get("quote") and ref["quote"] != chunk.text:
            raise Failure("quote_mismatch")
        live_citations.append(
            {
                "id": cid,
                "source": doc.source_id,
                "title": doc.title,
                "edition": doc.source.edition,
                "provider": doc.source.provider,
                "version": doc.version,
                "page": chunk.page,
                "headings": chunk.headings,
                "position": chunk.position,
                "digest": chunk.digest,
            }
        )
    proposals = validate_proposals(
        result["proposed_actions"],
        mode_spec,
        (context_local.get("concept") or {}).get("code"),
    )
    return result | {
        "citations": live_citations,
        "proposed_actions": proposals,
    }
