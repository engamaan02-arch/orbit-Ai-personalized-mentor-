"""Explicit opt-in two-request synthetic retest on a disposable database."""

import json
import os
import stat

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import transaction
from django.test import TransactionTestCase, override_settings

from study.postgres_checks import local_only

from .gateway import dispatch
from .groq import PASSAGE, QUERY, ROOT, Groq, _post, read_key
from .models import Usage
from .native_checks import enable_lab_extension
from .providers import GROQ, Failure, smoke_provider
from .rag import answer
from .retrieval import index_document, retrieve
from .tests import sample


class LiveRetest(TransactionTestCase):
    @override_settings(
        ORBIT_AI_MODE="offline", ORBIT_AI_VECTOR="pgvector", ORBIT_AI_EMBEDDING="1"
    )
    def test_science_then_english_rag(self):
        local_only()
        if (
            not transaction.get_autocommit()
            or settings.ORBIT_AI_STOP
            or os.environ.get("ORBIT_GROQ_SMOKE")
            != "confirmed-free-zdr-synthetic-5a4-two"
        ):
            raise Failure("disabled")
        read_key()
        enable_lab_extension()
        call_command("seed_demo")
        staff = User.objects.create_superuser("synthetic-author")
        student = User.objects.create_user("synthetic-reader")
        document = sample(
            staff, ("# Fixture\n" + PASSAGE + "\n\nAn unrelated topic.").encode()
        )
        index_document(staff, document)
        hits = retrieve(
            student, "Demo", QUERY, method="semantic", code=document.code, limit=1
        )
        if len(hits) != 1 or hits[0].text != PASSAGE:
            raise Failure("retrieval")
        folder = ROOT / ".audit" / "phase5a4"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if (
            folder.resolve() != folder
            or folder.stat().st_uid != os.getuid()
            or folder.stat().st_mode & 0o077
        ):
            raise Failure("configuration")
        # Exclusive creation consumes the allowance even if the first send is uncertain.
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
        with os.fdopen(
            os.open(folder / "live_retest.jsonl", flags, 0o600), "w"
        ) as journal:
            if stat.S_IMODE(os.fstat(journal.fileno()).st_mode) != 0o600:
                raise Failure("configuration")
            provider = Groq(_post, journal, steps=("science", "rag"))
            token = smoke_provider.set(provider)
            try:
                science, _ = dispatch(
                    student, "Demo", "summary", "text", {"step": "science"}, (GROQ,)
                )
                print("SCIENCE_ACCEPTED", json.dumps(science), flush=True)
                result = answer(
                    student,
                    "Demo",
                    QUERY,
                    language="English",
                    method="semantic",
                    code=document.code,
                    limit=1,
                )
                if result["status"] != "ok":
                    raise Failure(result["status"])
                if (
                    result["answer"] != PASSAGE
                    or result["citations"][0]["id"] != str(hits[0].pk)
                    or result["model"] != GROQ.identity
                ):
                    raise Failure("citation")
                print("RAG_ACCEPTED", json.dumps(result["answer"]), flush=True)
                rows = list(
                    Usage.objects.filter(
                        owner=student,
                        provider="Groq",
                        charged=True,
                    ).order_by("pk")
                )
                if len(rows) != 2 or any(
                    row.status != "ok"
                    or row.reported_input is None
                    or row.reported_output is None
                    for row in rows
                ):
                    raise Failure("usage")
                print(
                    "USAGE",
                    json.dumps(
                        [
                            dict(
                                status=row.status,
                                input=row.reported_input,
                                output=row.reported_output,
                                latency_ms=row.latency_ms,
                                cost=str(row.cost_inr)
                                if row.cost_inr is not None
                                else None,
                            )
                            for row in rows
                        ]
                    ),
                    flush=True,
                )
            finally:
                smoke_provider.reset(token)
