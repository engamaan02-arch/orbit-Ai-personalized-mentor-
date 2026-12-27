"""Controlled Question Intelligence service: generation, screening, review & import handoff.

Hard invariants:
- No candidate ever enters study.Question with state="Approved".
- Handoff always calls study.imports.commit() creating state="Pending" ONLY.
- Reviewed workspace requires live approved RAG evidence & reviewer separation.
- Student context stays internal (never transmitted to external providers).
"""

import json
import uuid

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils.text import slugify

from study import content as bank_content
from study import imports as bank_imports
from study import mastery, revision
from study.locking import lock_student
from study.models import AcademicSource, Concept, Question

from .gateway import dispatch
from .models import (
    CandidateReviewEvent,
    GenerationRequest,
    QuestionCandidate,
)
from .providers import EXTERNAL, TEXT, DataClass, Failure, enabled
from .qi_family import compute_identities, screen_duplicates_and_family
from .qi_screening import screen_candidate
from .qi_strategies import (
    MAX_BATCH_SIZE,
    POLICY_VERSION,
    SCHEMA_VERSION,
    STRATEGIES,
    estimate_difficulty,
    synthesize_offline_candidate,
)
from .retrieval import retrieve, unsafe


def _require_staff(user, perm: str):
    if not user or not user.is_active or not user.is_staff or not user.has_perm(perm):
        raise PermissionDenied


def _log(candidate: QuestionCandidate, actor, action: str, notes: str = "", **details):
    return CandidateReviewEvent.objects.create(
        candidate=candidate,
        actor=actor,
        action=action,
        notes=(notes or "")[:1000],
        details=details,
    )


def _source_for_request(workspace: str, source: AcademicSource | None):
    if workspace == "Demo":
        src = source or AcademicSource.objects.filter(category="Demo").first()
        if not src or src.category != "Demo" or not src.can_import or not src.can_store:
            raise Failure("rights")
        return src
    if (
        not source
        or source.category == "Demo"
        or not (source.can_import and source.can_store)
    ):
        raise Failure("rights")
    return source


def _make_family_slug(concept_code: str, strategy: str, req_pk: int, idx: int) -> str:
    return slugify(f"qi-{concept_code}-{strategy}-{req_pk}-{idx}")[:75]


def generate_candidates(
    actor,
    workspace: str,
    concept: Concept,
    *,
    learning_objective: str,
    strategy: str = "foundational",
    purpose: str | None = None,
    count: int = 1,
    source: AcademicSource | None = None,
    request_id: str | None = None,
    data_class: DataClass | None = None,
    routes=None,
) -> GenerationRequest:
    """Create a GenerationRequest and produce screened QuestionCandidate drafts."""
    _require_staff(actor, "intelligence.add_generationrequest")
    if workspace not in ("Demo", "Reviewed"):
        raise Failure("denied")
    if strategy not in STRATEGIES:
        raise Failure("invalid")
    if type(count) is not int or not 1 <= count <= MAX_BATCH_SIZE:
        raise Failure("input_limit")
    clean_obj = (learning_objective or "").strip()
    if not clean_obj or len(clean_obj) > 240 or unsafe(clean_obj):
        raise Failure("invalid")
    req_id = (request_id or uuid.uuid4().hex)[:64]

    # Idempotency check on request_id
    existing = GenerationRequest.objects.filter(request_id=req_id).first()
    if existing:
        return existing

    # Privacy fail-closed gate: external routes reject non-SYNTHETIC data
    chosen_routes = tuple(routes) if routes is not None else (TEXT,)
    effective_class = data_class or DataClass.PRIVATE
    if any(m in EXTERNAL for m in chosen_routes):
        if effective_class != DataClass.SYNTHETIC:
            raise Failure("denied")

    spec = STRATEGIES[strategy]
    assessment_purpose = purpose or spec.default_purpose
    if assessment_purpose not in {
        "Diagnostic",
        "Guided",
        "Retest",
        "Retention",
        "Practice",
        "Sectional",
        "Mock",
        "Simulation",
    }:
        raise Failure("invalid")

    src = _source_for_request(workspace, source)
    version, _ = mastery.catalog(workspace)
    req = GenerationRequest.objects.create(
        owner=actor,
        workspace=workspace,
        subject=concept.subject,
        concept=concept,
        syllabus_version=version.pk
        if version
        else ("demo-v1" if workspace == "Demo" else ""),
        learning_objective=clean_obj,
        difficulty="Unknown",
        question_type="Single MCQ",
        teaching_purpose=spec.label,
        assessment_purpose=assessment_purpose,
        requested_count=count,
        source_scope=src,
        strategy=strategy,
        provider_eligibility="offline_only",
        request_id=req_id,
        policy_version=POLICY_VERSION,
        state="Requested",
    )

    if not enabled():
        req.state = "Blocked"
        req.error_code = "disabled"
        req.save(update_fields=["state", "error_code", "updated"])
        return req

    # RAG grounding: require authorized evidence; never silently fabricate.
    try:
        chunks = retrieve(
            actor,
            workspace,
            clean_obj,
            limit=3,
            method="hybrid",
            concept_id=concept.pk,
        )
        if not chunks:
            chunks = retrieve(
                actor,
                workspace,
                concept.name,
                limit=3,
                method="hybrid",
                concept_id=concept.pk,
            )
    except Failure as exc:
        req.state = "Blocked"
        req.error_code = exc.code
        req.save(update_fields=["state", "error_code", "updated"])
        return req

    if not chunks:
        req.state = "Insufficient"
        req.error_code = "insufficient"
        req.save(update_fields=["state", "error_code", "updated"])
        return req

    source_texts = [c.text for c in chunks]
    primary = chunks[0]
    citation = {
        "id": str(primary.pk),
        "source": primary.document.source_id,
        "title": primary.document.title,
        "version": primary.document.version,
        "edition": primary.document.source.edition,
        "page": primary.page,
        "position": primary.position,
        "digest": primary.digest,
    }

    # Reserve quota cleanly through existing gateway.dispatch
    payload = {
        "system": "Generate candidate metadata grounded strictly in cited evidence.",
        "evidence": [
            {
                "id": str(primary.pk),
                "quote": primary.text,
                "version": primary.document.version,
                "digest": primary.digest,
            }
        ],
    }
    try:
        _, model = dispatch(
            actor,
            workspace,
            "candidate",
            "structured",
            payload,
            chosen_routes,
            data_class=effective_class,
        )
    except Failure as exc:
        req.state = (
            "Blocked"
            if exc.code in ("quota", "busy", "cooldown", "disabled")
            else "Failed"
        )
        req.error_code = exc.code
        req.save(update_fields=["state", "error_code", "updated"])
        return req

    with transaction.atomic():
        lock_student(actor)
        for i in range(count):
            raw = synthesize_offline_candidate(
                subject=concept.subject,
                concept_code=concept.pk,
                concept_name=concept.name,
                strategy_key=strategy,
                purpose=assessment_purpose,
                chunk_text=primary.text,
                index=i,
            )
            family = _make_family_slug(concept.pk, strategy, req.pk, i + 1)
            code = slugify(f"qc-{req.pk}-{i + 1}")[:75]
            diff = estimate_difficulty(
                prerequisites_count=len(raw["prerequisite_tags"]),
                reasoning_steps=max(spec.focus_steps, len(raw["steps"])),
                has_calculation=concept.subject in ("Physics", "Chemistry"),
                distractor_similarity=0.5,
                stem_length=len(raw["stem"]),
                application_depth=2 if strategy == "application" else 1,
            )
            cand_dict = {
                "subject": concept.subject,
                "stem": raw["stem"],
                "options": raw["options"],
                "key": raw["key"],
                "explanation": raw["explanation"],
                "source_citations": [citation],
                "provenance": {
                    "schema_version": SCHEMA_VERSION,
                    "policy_version": POLICY_VERSION,
                    "model": model.identity,
                    "offline": True,
                    "meta": raw["meta"],
                },
            }
            screen_status, screen_findings = screen_candidate(
                cand_dict, source_texts=source_texts
            )
            family_findings = screen_duplicates_and_family(
                raw["stem"], raw["options"], family, concept_id=concept.pk
            )
            all_findings = screen_findings + family_findings
            if any(f["severity"] == "Error" for f in all_findings):
                screen_status = "Failed"
            elif any(f["severity"] == "Warning" for f in all_findings):
                screen_status = "Warnings"

            fp, shape = compute_identities(raw["stem"], raw["options"])
            candidate = QuestionCandidate.objects.create(
                request=req,
                code=code,
                revision=1,
                workspace=workspace,
                subject=concept.subject,
                concept=concept,
                syllabus_version=req.syllabus_version,
                learning_objective=clean_obj,
                stem=raw["stem"],
                options=raw["options"],
                key=raw["key"],
                explanation=raw["explanation"],
                steps=raw["steps"],
                difficulty=diff["difficulty"],
                difficulty_rationale=diff["rationale"],
                difficulty_calibrated=False,
                misconception_tags=raw["misconception_tags"],
                prerequisite_tags=raw["prerequisite_tags"],
                family=family,
                purpose=assessment_purpose,
                strategy=strategy,
                source_citations=[citation],
                provenance=cand_dict["provenance"],
                screening_status=screen_status,
                screening_findings=all_findings,
                review_status="Pending",
                fingerprint=fp,
                shape=shape,
            )
            _log(
                candidate,
                actor,
                "Generated & screened",
                f"Screening: {screen_status} ({len(all_findings)} findings)",
                model=model.identity,
                schema_version=SCHEMA_VERSION,
            )
        req.state = "Generated"
        req.save(update_fields=["state", "updated"])
    return req


@transaction.atomic
def revise_candidate(
    actor, candidate_id: int, updates: dict, notes: str = ""
) -> QuestionCandidate:
    """Create a new candidate revision preserving full history and re-screening."""
    _require_staff(actor, "intelligence.change_questioncandidate")
    old = QuestionCandidate.objects.select_for_update().get(pk=candidate_id)
    stem = str(updates.get("stem", old.stem)).strip()
    options = list(updates.get("options", old.options))
    key = updates.get("key", old.key)
    explanation = str(updates.get("explanation", old.explanation)).strip()
    family = str(updates.get("family", old.family)).strip()
    meta = updates.get("meta", (old.provenance or {}).get("meta") or {})
    source_texts = list(updates.get("source_texts") or [])
    if not source_texts and old.source_citations:
        from .models import Chunk

        cids = [
            int(c["id"]) for c in old.source_citations if str(c.get("id", "")).isdigit()
        ]
        source_texts = list(
            Chunk.objects.filter(pk__in=cids).values_list("text", flat=True)
        )

    cand_dict = {
        "subject": old.subject,
        "stem": stem,
        "options": options,
        "key": key,
        "explanation": explanation,
        "source_citations": old.source_citations,
        "provenance": (old.provenance or {}) | {"meta": meta},
    }
    screen_status, screen_findings = screen_candidate(
        cand_dict, source_texts=source_texts
    )
    family_findings = screen_duplicates_and_family(
        stem, options, family, exclude_candidate_id=old.pk, concept_id=old.concept_id
    )
    all_findings = screen_findings + family_findings
    if any(f["severity"] == "Error" for f in all_findings):
        screen_status = "Failed"
    elif any(f["severity"] == "Warning" for f in all_findings):
        screen_status = "Warnings"

    next_rev = (
        QuestionCandidate.objects.filter(code=old.code)
        .order_by("-revision")
        .values_list("revision", flat=True)
        .first()
        + 1
    )
    fp, shape = compute_identities(stem, options)
    new_cand = QuestionCandidate.objects.create(
        request=old.request,
        code=old.code,
        revision=next_rev,
        parent=old,
        workspace=old.workspace,
        subject=old.subject,
        concept=old.concept,
        syllabus_version=old.syllabus_version,
        learning_objective=old.learning_objective,
        stem=stem,
        options=options,
        key=key,
        explanation=explanation,
        steps=old.steps,
        difficulty=old.difficulty,
        difficulty_rationale=old.difficulty_rationale,
        difficulty_calibrated=False,
        misconception_tags=old.misconception_tags,
        prerequisite_tags=old.prerequisite_tags,
        family=family,
        purpose=old.purpose,
        strategy=old.strategy,
        source_citations=old.source_citations,
        provenance=cand_dict["provenance"],
        screening_status=screen_status,
        screening_findings=all_findings,
        review_status="Pending",
        fingerprint=fp,
        shape=shape,
    )
    _log(new_cand, actor, "Revised", notes, parent=old.pk, screening=screen_status)
    return new_cand


@transaction.atomic
def review_candidate(
    actor, candidate_id: int, decision: str, notes: str = ""
) -> QuestionCandidate:
    """Staff review transition enforcing reviewer separation and screening gates."""
    _require_staff(actor, "intelligence.review_candidate")
    allowed = {"Revision requested", "Rejected", "Eligible for import"}
    if decision not in allowed:
        raise Failure("invalid")
    if not (notes or "").strip():
        raise Failure("invalid")
    cand = (
        QuestionCandidate.objects.select_for_update(of=("self",))
        .select_related("request")
        .get(pk=candidate_id)
    )
    if cand.review_status == "Imported pending":
        raise Failure("changed")
    # Reviewer separation: generator cannot self-approve Reviewed candidates for import.
    if (
        decision == "Eligible for import"
        and cand.workspace == "Reviewed"
        and cand.request.owner_id == actor.pk
    ):
        raise PermissionDenied("Independent reviewer required for Reviewed candidates.")
    if decision == "Eligible for import" and cand.screening_status == "Failed":
        raise Failure("screening_failed")
    cand.review_status = decision
    cand.reviewer = actor
    cand.reviewer_notes = notes.strip()[:1000]
    cand.save(update_fields=["review_status", "reviewer", "reviewer_notes", "updated"])
    _log(cand, actor, decision, notes)
    return cand


@transaction.atomic
def handoff_to_import(actor, candidate_id: int) -> tuple[QuestionCandidate, object]:
    """Idempotently hand off an eligible candidate into study.imports (Pending ONLY)."""
    _require_staff(actor, "study.add_question")
    _require_staff(actor, "intelligence.review_candidate")
    cand = (
        QuestionCandidate.objects.select_for_update(of=("self",))
        .select_related("request__source_scope", "concept")
        .get(pk=candidate_id)
    )
    if cand.imported_batch_id and cand.imported_question_id:
        return cand, cand.imported_batch
    if cand.review_status != "Eligible for import":
        raise Failure("review_required")
    if cand.screening_status == "Failed":
        raise Failure("screening_failed")
    source = cand.request.source_scope
    if not source or not (source.can_import and source.can_store):
        raise Failure("rights")

    row = {
        "code": cand.code,
        "family": cand.family,
        "concept": cand.concept_id,
        "reference": source.pk,
        "source": f"{source.name} ({source.reference}) [cand:{cand.code} r{cand.revision}]",
        "purpose": cand.purpose,
        "difficulty": cand.difficulty,
        "language": "English",
        "stem": cand.stem,
        "a": cand.options[0],
        "b": cand.options[1],
        "c": cand.options[2],
        "d": cand.options[3],
        "answer": "ABCD"[cand.key],
        "explanation": cand.explanation,
        "authoring": "Demo" if cand.workspace == "Demo" else "AI",
        "reserved": cand.purpose in ("Mock", "Simulation"),
    }
    raw = json.dumps([row], ensure_ascii=False).encode("utf-8")
    try:
        batch = bank_imports.commit(
            f"candidate-{cand.code}-r{cand.revision}.json",
            raw,
            actor.get_username(),
        )
    except ValidationError as exc:
        raise Failure("import_blocked") from exc

    q = Question.objects.get(code=cand.code)
    assert q.state == "Pending", "Import handoff must never bypass staff approval!"
    cand.imported_batch = batch
    cand.imported_question = q
    cand.review_status = "Imported pending"
    cand.save(
        update_fields=[
            "imported_batch",
            "imported_question",
            "review_status",
            "updated",
        ]
    )
    _log(
        cand,
        actor,
        "Imported pending",
        f"Batch {batch.token} -> Question {q.code} (state=Pending)",
        batch=str(batch.token),
        question_id=q.pk,
    )
    return cand, batch


def recommendation_specs(workspace: str, user=None) -> list[dict]:
    """Non-personal concept acquisition recommendations (no external student transfer)."""
    pool = bank_content.inventory(workspace)
    covered = set(pool.values_list("concept_id", flat=True))
    recs = []
    if user is not None:
        plan = revision.plan(user, workspace)
        for code, state in plan["states"].items():
            if not state["available"] or state["reopened"] or state["misses"] >= 2:
                recs.append(
                    {
                        "concept": code,
                        "reason": (
                            "missing_inventory"
                            if code not in covered
                            else "corrective_or_retest_gap"
                        ),
                        "suggested_strategy": (
                            "foundational"
                            if state["state"] in ("Unassessed", "Insufficient evidence")
                            else "retest"
                        ),
                    }
                )
    return recs
