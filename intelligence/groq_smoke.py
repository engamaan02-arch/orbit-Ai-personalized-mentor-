"""Opt-in disposable acceptance only. Never discovered by the normal suite."""

import json
import os
import stat
from contextlib import contextmanager
from time import monotonic

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import transaction
from django.test import TransactionTestCase, override_settings

from study.postgres_checks import local_only

from .gateway import dispatch
from .groq import PASSAGE, QUERY, ROOT, STEPS, Groq, _post, read_key
from .models import Usage
from .native_checks import enable_lab_extension
from .providers import GROQ, Failure, smoke_provider
from .rag import answer
from .retrieval import index_document, retrieve
from .tests import sample


@contextmanager
def batch(path, transport, *, resume=False):
    """A reservation with uncertain transport outcome is never replayable."""
    import fcntl

    flags = os.O_NOFOLLOW | os.O_APPEND | os.O_RDWR
    if not resume:
        flags |= os.O_CREAT | os.O_EXCL
    with os.fdopen(os.open(path, flags, 0o600), "a+") as journal:
        fcntl.flock(journal, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = os.fstat(journal.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_nlink != 1
            or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise Failure("configuration")
        provider = Groq(transport, journal)
        if resume:
            journal.seek(0)
            rows = [json.loads(line) for line in journal]
            # Count every attempt across processes. Require complete pairs and
            # allow continuation only after a content validation rejection.
            offset = 0
            while offset < len(rows):
                if provider.count >= len(STEPS) or offset + 1 >= len(rows):
                    raise Failure("quota")
                step = STEPS[provider.count]
                reservation = rows[offset]
                offset += 1
                # 5A.3 used a single outcome line. New runs persist one
                # independent usage event before the validation outcome.
                if rows[offset].get("event") == "usage":
                    if rows[offset].get("step") != step or offset + 1 >= len(rows):
                        raise Failure("quota")
                    offset += 1
                outcome = rows[offset]
                if (
                    reservation
                    != dict(step=step, reserved_input=1000, reserved_output=400)
                    or outcome.get("step") != step
                    or outcome.get("status") not in ("ok", "unsupported", "citation")
                ):
                    raise Failure("quota")
                offset += 1
                provider.count += 1
                if outcome["status"] != "ok" and offset < len(rows):
                    if set(rows[offset]) != {"continuation"}:
                        raise Failure("quota")
                    offset += 1
            if (
                not rows
                or provider.count >= len(STEPS)
                or rows[-1].get("status") not in ("unsupported", "citation")
            ):
                raise Failure("quota")
            provider.record(continuation=list(STEPS[provider.count :]))
        yield provider


def exercise(provider, student, doc):
    options = {"method": "semantic", "code": doc.code, "limit": 1}
    hits = retrieve(student, "Demo", QUERY, **options)
    if len(hits) != 1 or hits[0].text != PASSAGE:
        raise Failure("retrieval")
    token = smoke_provider.set(provider)
    try:
        remaining = STEPS[provider.count :]
        for step in remaining:
            if step in ("rag", "hinglish"):
                start = monotonic()
                response = answer(
                    student,
                    "Demo",
                    QUERY,
                    language="Hinglish" if step == "hinglish" else "English",
                    **options,
                )
                if response["status"] != "ok":
                    raise Failure(response["status"])
                if (
                    response["answer"] != PASSAGE
                    or response["citations"][0]["id"] != str(hits[0].pk)
                    or response["model"] != GROQ.identity
                ):
                    raise Failure("citation")
                print(
                    "RAG end-to-end ms", round(1000 * (monotonic() - start)), flush=True
                )
            else:
                dispatch(
                    student,
                    "Demo",
                    "summary",
                    "structured" if step == "json" else "text",
                    {"step": step},
                    (GROQ,),
                )
        if Usage.objects.filter(
            owner=student,
            provider=GROQ.provider,
            status="ok",
            reported_input__isnull=False,
            reported_output__isnull=False,
            charged=True,
        ).count() != len(remaining):
            raise Failure("usage")
    finally:
        smoke_provider.reset(token)


class LiveAcceptance(TransactionTestCase):
    @override_settings(
        ORBIT_AI_MODE="offline", ORBIT_AI_VECTOR="pgvector", ORBIT_AI_EMBEDDING="1"
    )
    def test_authorized_batch(self):
        local_only()
        if (
            not transaction.get_autocommit()
            or settings.ORBIT_AI_STOP
            or os.environ.get("ORBIT_GROQ_SMOKE") != "confirmed-free-zdr-synthetic-5a3"
        ):
            raise Failure("disabled")
        read_key()
        enable_lab_extension()
        call_command("seed_demo")
        actor = User.objects.create_superuser("fixture-editor")
        student = User.objects.create_user("fixture-reader")
        doc = sample(
            actor, ("# Fixture\n" + PASSAGE + "\n\nAn unrelated topic.").encode()
        )
        self.assertEqual(index_document(actor, doc), 2)
        folder = ROOT / ".audit" / "phase5a3"
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        if (
            folder.resolve() != folder
            or folder.stat().st_uid != os.getuid()
            or folder.stat().st_mode & 0o077
        ):
            raise Failure("configuration")
        with batch(
            folder / "live.jsonl",
            _post,
            resume=os.getenv("ORBIT_REMAINING_ONLY") == "1",
        ) as provider:
            exercise(provider, student, doc)
