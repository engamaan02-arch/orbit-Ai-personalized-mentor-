"""Offline web registry and an isolated, context-local acceptance route."""

import math
import re
import unicodedata
from contextvars import ContextVar
from dataclasses import dataclass
from enum import StrEnum
from hashlib import blake2b
from typing import Protocol

from django.conf import settings


class Failure(Exception):
    def __init__(self, code, *, input_tokens=None, output_tokens=None):
        self.code = code
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        super().__init__(code)


@dataclass(frozen=True)
class Model:
    provider: str
    name: str
    version: str
    capabilities: tuple[str, ...]
    dimensions: int = 0

    @property
    def identity(self):
        return f"{self.provider}/{self.name}/{self.version}/{self.dimensions}"


@dataclass(frozen=True)
class Reply:
    value: object
    input_tokens: int | None = None
    output_tokens: int | None = None


class Provider(Protocol):
    model: Model

    def invoke(
        self, capability: str, payload: dict, *, timeout: float, max_output: int
    ) -> Reply: ...


def words(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.findall(r"[\w\u0900-\u097f]+", text)


def terms(text):
    # Controlled scientific synonym & bilingual vocabulary for zero-cost retrieval.
    # Preserves deterministic offline/feature-hash/1/256 identity (not a learned model).
    aliases = {
        "voltage": "voltage",
        "volts": "voltage",
        "volt": "voltage",
        "resistor": "resistance",
        "resistors": "resistance",
        "ohms": "ohm",
        "ohmic": "ohm",
        "potentialdifference": "voltage",
        "conductance": "conductance",
        "current": "current",
        "ampere": "current",
        "molarity": "concentration",
        "moles": "mole",
        "mol": "mole",
        "molecules": "molecule",
        "atoms": "atom",
        "stoichiometric": "stoichiometry",
        "enthalpy": "enthalpy",
        "entropy": "entropy",
        "spontaneous": "spontaneity",
        "equilibrium": "equilibrium",
        "catalysts": "catalyst",
        "mitochondria": "mitochondrion",
        "mitochondrial": "mitochondrion",
        "ribosomes": "ribosome",
        "ribosomal": "ribosome",
        "lysosomes": "lysosome",
        "lysosomal": "lysosome",
        "chloroplasts": "chloroplast",
        "chloroplast": "chloroplast",
        "prokaryotes": "prokaryote",
        "prokaryotic": "prokaryote",
        "eukaryotes": "eukaryote",
        "eukaryotic": "eukaryote",
        "enzymes": "enzyme",
        "enzymatic": "enzyme",
        "meiosis": "meiosis",
        "mitosis": "mitosis",
        "विद्युतधारा": "current",
        "धारा": "current",
        "विभवांतर": "voltage",
        "प्रतिरोध": "resistance",
        "वेग": "velocity",
        "गति": "speed",
        "त्वरण": "acceleration",
        "ऊर्जा": "energy",
        "शक्ति": "power",
        "कार्य": "work",
        "बल": "force",
        "मोल": "mole",
        "मोलर": "molar",
        "सांद्रता": "concentration",
        "साम्यावस्था": "equilibrium",
        "कोशिका": "cell",
        "माइटोकॉन्ड्रिया": "mitochondrion",
        "राइबोसोम": "ribosome",
        "लाइसोसोम": "lysosome",
        "हरितलवक": "chloroplast",
        "प्रोटीन": "protein",
        "एंजाइम": "enzyme",
    }
    norm = (
        text.casefold()
        .replace("potential difference", "voltage")
        .replace("molar mass", "molar_mass")
        .replace("drift velocity", "drift_velocity")
        .replace("limiting reagent", "limiting_reagent")
        .replace("gibbs energy", "gibbs")
        .replace("free energy", "gibbs")
        .replace("crossing over", "crossing_over")
        .replace("oxidative phosphorylation", "oxidative_phosphorylation")
    )
    return [aliases.get(w, w) for w in words(norm)]


def local_vector(text, dimensions):
    result = [0.0] * dimensions
    for key in terms(text):
        n = int.from_bytes(blake2b(key.encode(), digest_size=8).digest(), "big")
        result[n % dimensions] += 1 if n >> 63 else -1
    size = math.hypot(*result) or 1
    return [v / size for v in result]


class Offline:
    def __init__(self, model):
        self.model = model

    def invoke(self, capability, payload, *, timeout, max_output):
        if capability == "embed":
            return Reply(
                [local_vector(t, self.model.dimensions) for t in payload["texts"]]
            )
        first = payload["evidence"][0]
        if capability == "text":
            return Reply(first["quote"])
        return Reply({"answer": first["quote"], "citations": [first["id"]]})


TEXT = Model("offline", "extract", "1", ("text", "structured"))
BACKUP = Model("offline-backup", "quote", "1", ("structured", "text"))
VECTOR = Model("offline", "feature-hash", "1", ("embed",), 256)
VECTOR2 = Model("offline", "feature-hash", "2", ("embed",), 128)
GROQ = Model("Groq", "openai/gpt-oss-20b", "smoke-1", ("text", "structured"))
GEMINI = Model("Gemini", "gemini-3.1-flash-lite", "fixture-1", ("text", "structured"))
EXTERNAL = (GROQ, GEMINI)
smoke_provider = ContextVar("smoke_provider", default=None)
APPROVED = (TEXT, BACKUP, VECTOR, VECTOR2)


class DataClass(StrEnum):
    SYNTHETIC = "synthetic"
    PUBLIC_ACADEMIC = "public_academic"
    PRIVATE = "private"
    RESTRICTED = "restricted"
    SENSITIVE = "sensitive"


@dataclass(frozen=True)
class Profile:
    context_tokens: int
    output_tokens: int
    input_modalities: tuple[str, ...]
    languages: tuple[str, ...]
    reasoning: str
    free_published: bool
    allowed_data: tuple[DataClass, ...]
    # Orbit ceilings, independent of the provider's project entitlements.
    requests: int
    timeout_seconds: int


PROFILES = {
    GROQ: Profile(
        131072,
        65536,
        ("text",),
        ("English", "Hindi", "Hinglish"),
        "reasoning model; only fixed fixtures evaluated",
        True,
        (DataClass.SYNTHETIC,),
        5,
        15,
    ),
    GEMINI: Profile(
        1048576,
        65536,
        ("text", "image", "pdf", "audio", "video"),
        ("English", "Hindi", "Hinglish"),
        "lightweight reasoning; multilingual quality unverified",
        True,
        (DataClass.SYNTHETIC,),
        4,
        15,
    ),
}


def acceptance_adapters():
    configured = smoke_provider.get()
    if configured is None:
        return ()
    return configured if isinstance(configured, tuple) else (configured,)


def acceptance_routes(capability, preferred=None):
    """Only explicitly installed fixture adapters can participate."""
    if preferred is not None and preferred not in EXTERNAL:
        raise Failure("unapproved")
    installed = {adapter.model for adapter in acceptance_adapters()}
    ordered = EXTERNAL if preferred is None else (preferred,) + EXTERNAL
    return tuple(
        model
        for model in dict.fromkeys(ordered)
        if model in EXTERNAL and model in installed and capability in model.capabilities
    )


def embedding_model():
    for model in (VECTOR, VECTOR2):
        if model.version == settings.ORBIT_AI_EMBEDDING:
            return model
    raise Failure("unapproved")


REGISTRY = {m.identity: Offline(m) for m in APPROVED}


def enabled():
    return settings.ORBIT_AI_MODE == "offline" and not settings.ORBIT_AI_STOP


def availability():
    return [
        dict(
            provider=m.provider,
            model=m.name,
            version=m.version,
            capabilities=m.capabilities,
            available=enabled() and m.identity in REGISTRY,
        )
        for m in APPROVED
    ] + [
        dict(
            provider=model.provider,
            model=model.name,
            version=model.version,
            available=False,
            capabilities=model.capabilities,
            profile=PROFILES[model],
        )
        for model in EXTERNAL
    ]


def resolve(model, capability):
    if not enabled():
        raise Failure("disabled")
    if (
        settings.ORBIT_ENV == "test"
        and model in EXTERNAL
        and capability in model.capabilities
    ):
        for provider in acceptance_adapters():
            if provider.model == model:
                return provider
    if model not in APPROVED:
        raise Failure("unapproved")
    provider = REGISTRY.get(model.identity)
    if provider is None:
        raise Failure("unavailable")
    if provider.model != model or capability not in model.capabilities:
        raise Failure("unapproved")
    return provider
