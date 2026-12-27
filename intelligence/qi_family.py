"""Question family, duplicate, and paraphrase screening using local features only.

Never sends question-bank content to external embedding APIs.
Thresholds are heuristic screening aids — false positives and false negatives remain possible.
"""

import json
import math
import re

from study.models import Attempt, Question
from study.validation import digest, normalize

from .models import QuestionCandidate
from .providers import local_vector

PARAPHRASE_THRESHOLD = 0.85
VECTOR_DIM = 256


def compute_identities(stem: str, options: list[str]) -> tuple[str, str]:
    norm_stem = normalize(stem or "")
    fingerprint = digest(
        json.dumps([norm_stem, sorted(normalize(str(o)) for o in (options or []))])
    )
    shape = digest(re.sub(r"\d+(?:\.\d+)?", "#", norm_stem))
    return fingerprint, shape


def _cosine(a: list[float], b: list[float]) -> float:
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def screen_duplicates_and_family(
    stem: str,
    options: list[str],
    family: str,
    *,
    exclude_candidate_id: int | None = None,
    concept_id: str | None = None,
) -> list[dict]:
    """Screen against canonical Question bank and existing QuestionCandidates."""
    fingerprint, shape = compute_identities(stem, options)
    findings = []

    # 1. Canonical study.Question checks (exact/reordered options & numeric variants)
    if Question.objects.filter(fingerprint=fingerprint).exists():
        findings.append(
            {
                "severity": "Error",
                "code": "exact_duplicate_bank",
                "message": "Exact or option-reordered duplicate already exists in question bank.",
            }
        )
    elif Question.objects.filter(shape=shape).exists():
        findings.append(
            {
                "severity": "Warning",
                "code": "numeric_variant_bank",
                "message": "Matches numeric/template shape of an existing question. Share the same family to preserve independence.",
            }
        )

    if Question.objects.filter(family=family).exists():
        findings.append(
            {
                "severity": "Warning",
                "code": "existing_family_bank",
                "message": f"Family '{family}' already exists in question bank. Verify independence before retest/retention use.",
            }
        )

    # 2. Existing QuestionCandidate checks
    cand_qs = QuestionCandidate.objects.all()
    if exclude_candidate_id:
        cand_qs = cand_qs.exclude(pk=exclude_candidate_id)
    if cand_qs.filter(fingerprint=fingerprint).exists():
        findings.append(
            {
                "severity": "Warning",
                "code": "duplicate_candidate",
                "message": "Duplicate of an existing candidate draft.",
            }
        )
    elif cand_qs.filter(shape=shape).exists():
        findings.append(
            {
                "severity": "Warning",
                "code": "numeric_variant_candidate",
                "message": "Numerical/template variation of an existing candidate draft.",
            }
        )

    # 3. Local feature-hash paraphrase check (bounded sample, zero external calls)
    target_vec = local_vector(stem, VECTOR_DIM)
    pool = Question.objects.all()
    if concept_id:
        pool = pool.filter(concept_id=concept_id)
    for existing_code, existing_family, existing_stem in pool.values_list(
        "code", "family", "stem"
    )[:200]:
        sim = _cosine(target_vec, local_vector(existing_stem, VECTOR_DIM))
        if sim >= PARAPHRASE_THRESHOLD:
            findings.append(
                {
                    "severity": "Warning",
                    "code": "near_duplicate_paraphrase",
                    "message": (
                        f"High local similarity ({sim:.2f} >= {PARAPHRASE_THRESHOLD}) with "
                        f"'{existing_code}' (family '{existing_family}'). Possible paraphrase."
                    ),
                }
            )
            break

    return findings


def is_family_exposed_to_user(user, family: str, *, shape: str = "") -> bool:
    """Internal check: numeric variation or exact family exposure disqualifies independence."""
    if Attempt.objects.filter(user=user, family=family).exists():
        return True
    if shape and Attempt.objects.filter(user=user, question__shape=shape).exists():
        return True
    return False
