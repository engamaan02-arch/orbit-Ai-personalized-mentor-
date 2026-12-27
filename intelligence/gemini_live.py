"""Explicit one-shot developer acceptance, never discovered by ordinary tests."""

import json
import os
import stat
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import transaction
from django.test import TransactionTestCase, override_settings

from study.postgres_checks import local_only

from . import gemini
from .gateway import dispatch
from .groq import PASSAGE, QUERY, ROOT
from .models import Usage
from .native_checks import enable_lab_extension
from .providers import GEMINI, DataClass, Failure, smoke_provider
from .rag import answer
from .retrieval import index_document, retrieve
from .tests import sample


def exercise(provider, student, document):
    options = dict(method="semantic", code=document.code, limit=1)
    hits = retrieve(student, "Demo", QUERY, **options)
    if len(hits) != 1 or hits[0].text != PASSAGE:
        raise Failure("retrieval")
    token = smoke_provider.set(provider)
    results = []
    try:
        for step in provider.steps:
            if step == "rag":
                response = answer(
                    student,
                    "Demo",
                    QUERY,
                    language="English",
                    data_class=DataClass.SYNTHETIC,
                    **options,
                )
                if response["status"] != "ok":
                    raise Failure(response["status"])
                if (
                    response["answer"] != PASSAGE
                    or response["citations"][0]["id"] != str(hits[0].pk)
                    or response["model"] != GEMINI.identity
                ):
                    raise Failure("citation")
                value = {"answer": response["answer"], "citation": "C1"}
            else:
                value, model = dispatch(
                    student,
                    "Demo",
                    "summary",
                    "text" if step == "basic" else "structured",
                    {"step": step},
                    (GEMINI,),
                    data_class=DataClass.SYNTHETIC,
                )
                if model != GEMINI:
                    raise Failure("malformed")
            results.append((step, value))
            print("ACCEPTED", step, json.dumps(value), flush=True)
        rows = list(
            Usage.objects.filter(
                owner=student, provider=GEMINI.provider, charged=True
            ).order_by("pk")
        )
        if len(rows) != len(provider.steps) or any(
            row.status != "ok"
            or row.reported_input is None
            or row.reported_output is None
            or row.cost_inr is not None
            for row in rows
        ):
            raise Failure("usage")
        return results
    finally:
        smoke_provider.reset(token)
        # Preserve application outcomes even if a later fixture fails.
        print(
            "USAGE",
            json.dumps(
                list(
                    Usage.objects.filter(
                        owner=student, provider=GEMINI.provider, charged=True
                    )
                    .order_by("pk")
                    .values(
                        "status",
                        "reported_input",
                        "reported_output",
                        "latency_ms",
                    )
                )
            ),
            flush=True,
        )


class LiveAcceptance(TransactionTestCase):
    @override_settings(
        ORBIT_AI_MODE="offline", ORBIT_AI_VECTOR="pgvector", ORBIT_AI_EMBEDDING="1"
    )
    def test_authorized_batch(self):
        local_only()
        if (
            not transaction.get_autocommit()
            or settings.ORBIT_AI_STOP
            or os.getenv("ORBIT_GEMINI_SMOKE")
            != "confirmed-free-adult-synthetic-5a6-four"
        ):
            raise Failure("disabled")
        gemini.read_key()
        enable_lab_extension()
        call_command("seed_demo")
        staff = User.objects.create_superuser("fixture-author")
        reader = User.objects.create_user("fixture-reader")
        doc = sample(staff, ("# Fixture\n" + PASSAGE + "\n\nUnrelated.").encode())
        self.assertEqual(index_document(staff, doc), 2)
        folder = ROOT / ".audit" / "phase5a6"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if (
            folder.resolve() != folder
            or folder.stat().st_uid != os.getuid()
            or folder.stat().st_mode & 0o077
        ):
            raise Failure("configuration")
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
        with os.fdopen(os.open(folder / "live.jsonl", flags, 0o600), "w") as journal:
            if stat.S_IMODE(os.fstat(journal.fileno()).st_mode) != 0o600:
                raise Failure("configuration")
            provider = gemini.Gemini(gemini._post, journal)
            # Scoped to this exclusive run. Normal application settings remain disabled.
            with patch.object(gemini, "LIVE_AUTHORIZED", True):
                exercise(provider, reader, doc)
