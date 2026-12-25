"""Structural validation only. No inference of academic correctness."""

import hashlib
import json
import re
import unicodedata

from django.core.exceptions import ValidationError
from django.core.validators import validate_slug


def normalize(value):
    text = " ".join(unicodedata.normalize("NFC", value).casefold().split())
    return re.sub(r"\s*([=+×÷*/^−])\s*", r"\1", text)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def identify(q):
    stem = normalize(q.stem or "")
    options = q.options if isinstance(q.options, list) else []
    q.fingerprint = digest(
        json.dumps([stem, sorted(normalize(str(o)) for o in options)])
    )
    q.shape = digest(re.sub(r"\d+(?:\.\d+)?", "#", stem))


def validate(q):
    if not q.family:
        raise ValidationError("Family required.")
    validate_slug(q.family)
    if (
        not isinstance(q.options, list)
        or len(q.options) != 4
        or any(not isinstance(x, str) or not x.strip() for x in q.options)
        or len({normalize(x) for x in q.options}) != 4
    ):
        raise ValidationError("Provide four distinct, non-empty text options.")
    if type(q.key) is not int or q.key not in range(4):
        raise ValidationError("Answer must identify one option, 0–3.")
    if not all(
        (s or "").strip() for s in [q.stem, q.source, q.explanation, q.syllabus]
    ):
        raise ValidationError(
            "Stem, source reference, syllabus and explanation are required."
        )
    if any(
        re.search(
            r"(?i)\b(?:answer key|correct (?:answer|option))\s*[:=]\s*[a-d]\b", value
        )
        for value in [q.stem, *q.options]
    ):
        raise ValidationError(
            "Remove the answer-key annotation from the question or choices."
        )
    if q.diagram and not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:png|jpg|webp)", q.diagram):
        raise ValidationError("Use an authorized local PNG, JPG or WebP filename.")
    if q.reserved and q.purpose not in ("Mock", "Simulation", "Sectional"):
        raise ValidationError("Reserve only mock, simulation or sectional questions.")
    if q.purpose in ("Mock", "Simulation") and not q.reserved:
        raise ValidationError("Reserve mock and simulation items.")
    for text in [q.stem, *q.options, q.short, q.explanation]:
        if len(text) > 12000 or "\x00" in text:
            raise ValidationError("Invalid or oversized text.")
        if "$$" in text or q.notation == "TeX" or "\\(" in text or "\\[" in text:
            depth = 0
            for token in re.findall(r"(?<!\\)[{}]", text):
                depth += 1 if token == "{" else -1
                if depth < 0 or depth > 50:
                    raise ValidationError("Invalid TeX nesting.")
            if (
                depth
                or text.count("$$") % 2
                or text.count("\\(") != text.count("\\)")
                or text.count("\\[") != text.count("\\]")
            ):
                raise ValidationError("Unbalanced TeX delimiters or braces.")
