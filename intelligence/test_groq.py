import json
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from study.test_diagnostics import DiagnosticFixture

from .gateway import dispatch
from .groq import PASSAGE, Groq, _post, parse, read_key, request_body
from .groq_smoke import exercise
from .models import Gate, Usage
from .providers import GROQ, TEXT, Failure, resolve, smoke_provider
from .retrieval import index_document
from .tests import sample


def fixture(content):
    return dict(
        model=GROQ.name,
        choices=[
            dict(finish_reason="stop", message=dict(content=content, role="assistant"))
        ],
        usage=dict(prompt_tokens=100, completion_tokens=50, total_tokens=150),
    )


@override_settings(
    ORBIT_AI_MODE="offline",
    ORBIT_AI_STOP=False,
    ORBIT_AI_VECTOR="portable",
    ORBIT_AI_EMBEDDING="1",
)
class Protocol(DiagnosticFixture, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.log = self.enterContext(TemporaryFile("w+"))
        self.http = Mock()
        self.provider = Groq(self.http, self.log)

    def test_synthetic_flow_and_cap(self):
        doc = sample(self.staff, ("# Fixture\n" + PASSAGE + "\n\nUnrelated.").encode())
        index_document(self.staff, doc)
        self.http.side_effect = [
            fixture(s)
            for s in [
                "ORBIT",
                '{"answer":"blue"}',
                "6 V / 3 ohms = 2 A.",
                json.dumps({"answer": PASSAGE, "citations": ["C1"]}),
                json.dumps(
                    {
                        "answer": PASSAGE,
                        "citations": ["C1"],
                        "explanation": "Voltage 6 V hai.",
                    }
                ),
            ]
        ]
        exercise(self.provider, self.u, doc)
        self.assertEqual(self.http.call_count, 5)
        for call in self.http.call_args_list:
            raw = call.args[0]
            self.assertLessEqual(len(raw), 750)
            self.assertEqual(json.loads(raw)["max_completion_tokens"], 400)
            self.assertNotIn(b"context", raw)
            self.assertNotIn(b"student", raw)
        with self.assertRaisesRegex(Failure, "quota"):
            self.provider.invoke("text", {"step": "basic"}, timeout=1, max_output=400)
        self.assertFalse(
            Usage.objects.filter(provider="Groq", cost_inr__isnull=False).exists()
        )

    def test_no_default_route(self):
        with self.assertRaisesRegex(Failure, "unapproved"):
            resolve(GROQ, "text")
        with self.assertRaisesRegex(Failure, "denied"):
            dispatch(self.u, "Reviewed", "summary", "text", {}, (GROQ,))
        with self.assertRaisesRegex(Failure, "denied"):
            dispatch(self.u, "Demo", "summary", "text", {}, (GROQ, TEXT))
        self.http.assert_not_called()

    def test_http_error_categories(self):
        with (
            patch("intelligence.groq.read_key", return_value="canary"),
            patch("intelligence.groq.http.client.HTTPSConnection") as conn,
            patch.dict(
                "os.environ",
                {
                    "ORBIT_GROQ_SMOKE": "confirmed-free-zdr-synthetic-5a3",
                    "ORBIT_AI_STOP": "0",
                },
            ),
            self.settings(ORBIT_AI_VECTOR="pgvector", ORBIT_ENV="test"),
        ):
            for status, code in [
                (401, "auth"),
                (403, "auth"),
                (402, "billing"),
                (429, "rate_limit"),
                (302, "transport"),
                (503, "transport"),
            ]:
                response = conn.return_value.getresponse.return_value
                response.status = status
                response.read.return_value = (
                    b'{"usage":{"prompt_tokens":17,"completion_tokens":0}}'
                )
                with self.assertRaisesRegex(Failure, code) as raised:
                    _post(request_body("basic", "text", {"step": "basic"}, 400), 1)
                self.assertEqual(raised.exception.input_tokens, 17)
                self.assertEqual(raised.exception.output_tokens, 0)
            conn.return_value.request.side_effect = TimeoutError
            with self.assertRaisesRegex(Failure, "timeout"):
                _post(request_body("basic", "text", {"step": "basic"}, 400), 1)

    def test_quota_no_retry(self):
        token = smoke_provider.set(self.provider)
        self.addCleanup(smoke_provider.reset, token)
        self.http.side_effect = Failure("rate_limit")
        for status in ("rate_limit", "cooldown"):
            with self.assertRaisesRegex(Failure, status):
                dispatch(self.u, "Demo", "summary", "text", {"step": "basic"}, (GROQ,))
        self.assertEqual(self.http.call_count, 1)
        self.assertIn("Groq", Gate.objects.get().circuits)

    def test_redaction_and_failure_stop(self):
        self.http.side_effect = RuntimeError("canary-secret")
        for status in ("failure", "quota"):
            with self.assertRaisesRegex(Failure, status):
                self.provider.invoke(
                    "text", {"step": "basic"}, timeout=1, max_output=400
                )
        self.log.seek(0)
        self.assertNotIn("canary", self.log.read())
        self.http.assert_called_once()

    def test_untrusted_or_malformed(self):
        with self.assertRaisesRegex(Failure, "denied"):
            request_body(
                "basic", "text", {"step": "basic", "private": "not allowed"}, 400
            )
        with self.assertRaisesRegex(Failure, "denied"):
            request_body("rag", "structured", {"query": "anything"}, 400)
        for row in [
            fixture("ORBIT") | {"model": "wrong"},
            fixture("ORBIT") | {"usage": {}},
            fixture("ORBIT") | {"choices": []},
            fixture("ORBIT")
            | {
                "usage": dict(
                    prompt_tokens=1001, completion_tokens=1, total_tokens=1002
                )
            },
        ]:
            with self.assertRaises(Failure):
                parse(row, "basic", {}, 400)
        with self.assertRaisesRegex(Failure, "citation"):
            parse(fixture('{"answer":"fake","citations":["C2"]}'), "rag", {}, 400)

    def test_private_file(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        path = root / ".env.ai"
        config = (
            "ORBIT_AI_MODE=off\nORBIT_AI_STOP=0\nORBIT_GROQ_MODEL="
            + GROQ.name
            + "\nORBIT_GROQ_API_KEY=gsk_"
            + "x" * 32
        )
        with (
            patch("intelligence.groq.ROOT", root),
            patch("intelligence.groq.subprocess.run") as git,
        ):
            git.return_value = Mock(returncode=0, stdout=b"")
            path.write_text(config)
            path.chmod(0o600)
            self.assertEqual(len(read_key()), 36)
            for data in (
                config.replace("STOP=0", "STOP=1"),
                config.replace(GROQ.name, "unapproved"),
                config + "\nORBIT_AI_MODE=off",
            ):
                path.write_text(data)
                with self.assertRaisesRegex(Failure, "configuration"):
                    read_key()
            path.write_text(config)
            path.chmod(0o644)
            with self.assertRaises(Failure):
                read_key()
            path.chmod(0o600)
            git.return_value.stdout = b".env.ai"
            with self.assertRaises(Failure):
                read_key()

    def test_ui_limits(self):
        with self.settings(ORBIT_AI_LIMITS={"daily": 0}):
            sample(self.staff)
            self.assertContains(
                self.client.post("/ai/", {"query": "voltage"}), "Quota exhausted"
            )
        with patch("intelligence.views.answer", return_value={"status": "unavailable"}):
            self.assertContains(
                self.client.post("/ai/", {"query": "voltage"}), "Evidence unavailable"
            )
        self.assertContains(self.client.get("/ai/"), GROQ.name)

    def test_failed_science_counts_and_only_unused_steps_resume(self):
        from .groq_smoke import batch

        path = Path(self.enterContext(TemporaryDirectory())) / "journal"
        self.http.side_effect = [
            fixture("ORBIT"),
            fixture('{"answer":"blue"}'),
            fixture("unexpected"),
        ]
        with batch(path, self.http) as p:
            for name in ["basic", "json", "science"]:
                if name == "science":
                    with self.assertRaisesRegex(Failure, "unsupported"):
                        p.invoke("text", {"step": name}, timeout=5, max_output=400)
                else:
                    p.invoke(
                        "text" if name == "basic" else "structured",
                        {"step": name},
                        timeout=5,
                        max_output=400,
                    )
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(
            rows[-2], dict(step="science", event="usage", input=100, output=50)
        )
        self.assertEqual(rows[-1]["status"], "unsupported")
        with batch(path, self.http, resume=True) as p:
            self.assertEqual(p.count, 3)
            with self.assertRaisesRegex(Failure, "denied"):
                p.invoke("text", {"step": "basic"}, timeout=5, max_output=400)
        with (
            self.assertRaisesRegex(Failure, "quota"),
            batch(path, self.http, resume=True),
        ):
            self.fail()
        self.assertEqual(self.http.call_count, 3)
        for text in (r"I=2\,\mathrm{A}", "current is 2.0 A"):
            self.assertEqual(parse(fixture(text), "science", {}, 400).value, text)
        with self.assertRaisesRegex(Failure, "unsupported"):
            parse(fixture("1.2 A"), "science", {}, 400)

    def test_unknown_transport_and_spent_journal_are_closed(self):
        from .groq import STEPS
        from .groq_smoke import batch

        path = Path(self.enterContext(TemporaryDirectory())) / "audit"
        path.touch(mode=0o600)
        rows = []
        for step in STEPS:
            rows.append(dict(step=step, reserved_input=1000, reserved_output=400))
            rows.append(dict(step=step, status="ok"))
        for history in [
            rows[:1],
            rows[:1] + [dict(step="basic", status="timeout")],
            rows,
            rows[:-1] + [dict(step="hinglish", status="citation")],
        ]:
            path.write_text("".join(json.dumps(r) + "\n" for r in history))
            with (
                self.assertRaisesRegex(Failure, "quota"),
                batch(path, self.http, resume=True),
            ):
                self.fail()
        self.http.assert_not_called()
