"""Provider protocol regressions use only synthetic fixtures and mocked HTTPS."""

import json
from tempfile import TemporaryFile
from unittest.mock import Mock, patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from study.test_diagnostics import DiagnosticFixture

from .gateway import dispatch
from .gemini import Gemini, _post, meter, read_key, request_body
from .groq import PASSAGE, QUERY, Groq
from .models import Gate, Usage
from .providers import (
    GEMINI,
    GROQ,
    PROFILES,
    DataClass,
    Failure,
    Model,
    acceptance_routes,
    availability,
    smoke_provider,
)
from .rag import answer
from .retrieval import index_document
from .test_groq import fixture as groq_fixture
from .tests import sample


def fixture(text, *, reason="STOP"):
    return dict(
        modelVersion=GEMINI.name,
        candidates=[
            dict(
                finishReason=reason,
                content=dict(role="model", parts=[dict(text=text)]),
            )
        ],
        usageMetadata=dict(
            promptTokenCount=80,
            candidatesTokenCount=20,
            thoughtsTokenCount=10,
            totalTokenCount=110,
        ),
    )


@override_settings(
    ORBIT_AI_MODE="offline",
    ORBIT_AI_STOP=False,
    ORBIT_AI_VECTOR="portable",
    ORBIT_AI_EMBEDDING="1",
    ORBIT_ENV="test",
)
class GeminiProtocol(DiagnosticFixture, TestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.transport = Mock()
        self.journal = self.enterContext(TemporaryFile("w+"))

    def install(self, *adapters):
        token = smoke_provider.set(adapters if len(adapters) != 1 else adapters[0])
        self.addCleanup(smoke_provider.reset, token)

    def provider(self, steps=("basic",), transport=None):
        return Gemini(
            transport if transport is not None else self.transport,
            self.journal,
            steps=steps,
        )

    def send(self, models=(GEMINI,), **kwargs):
        return dispatch(
            self.u,
            "Demo",
            "summary",
            "text",
            {"step": "basic"},
            models,
            data_class=kwargs.pop("data_class", DataClass.SYNTHETIC),
            **kwargs,
        )

    def test_text_and_structured_usage(self):
        self.install(self.provider(("basic", "json")))
        self.transport.side_effect = [fixture("ORBIT"), fixture('{"answer":"blue"}')]
        self.assertEqual(self.send(), ("ORBIT", GEMINI))
        result, model = dispatch(
            self.u,
            "Demo",
            "summary",
            "structured",
            {"step": "json"},
            (GEMINI,),
            data_class=DataClass.SYNTHETIC,
        )
        self.assertEqual((result, model), ({"answer": "blue"}, GEMINI))
        self.assertEqual(
            list(Usage.objects.values_list("reported_input", "reported_output")),
            [(80, 30), (80, 30)],
        )
        self.assertFalse(Usage.objects.filter(cost_inr__isnull=False).exists())
        self.journal.seek(0)
        records = [json.loads(line) for line in self.journal]
        events = [r for r in records if r.get("event") == "usage"]
        self.assertEqual(events[0]["reasoning"], 10)
        self.assertEqual(events[0]["visible"], 20)
        self.assertEqual(events[0]["output"], 30)

    def test_rejected_json_preserves_usage(self):
        self.install(self.provider(("json",)))
        self.transport.return_value = fixture('{"answer":"wrong","answer":"blue"}')
        with self.assertRaisesRegex(Failure, "schema"):
            dispatch(
                self.u,
                "Demo",
                "summary",
                "structured",
                {"step": "json"},
                (GEMINI,),
                data_class=DataClass.SYNTHETIC,
            )
        row = Usage.objects.get()
        self.assertEqual(
            (row.status, row.reported_input, row.reported_output), ("schema", 80, 30)
        )
        self.assertTrue(row.charged)
        self.assertIsNone(row.cost_inr)

    def test_partial_and_missing_usage(self):
        self.install(self.provider())
        self.transport.return_value = fixture("ORBIT") | {
            "usageMetadata": {"promptTokenCount": 42}
        }
        with self.assertRaisesRegex(Failure, "usage"):
            self.send()
        row = Usage.objects.get()
        self.assertEqual(row.reported_input, 42)
        self.assertIsNone(row.reported_output)
        self.assertTrue(row.charged)
        explicit, valid = meter(
            {
                "usageMetadata": {
                    "promptTokenCount": 10,
                    "candidatesTokenCount": 0,
                    "totalTokenCount": 10,
                }
            }
        )
        self.assertTrue(valid)
        self.assertEqual(explicit["output"], 0)
        self.assertEqual(meter({})[0], {"input": None, "output": None})

    def test_truncation_and_timeout(self):
        self.install(self.provider())
        self.transport.return_value = fixture("ORBIT", reason="MAX_TOKENS")
        with self.assertRaisesRegex(Failure, "truncated"):
            self.send()
        self.assertEqual(Usage.objects.get().reported_output, 30)
        self.transport.assert_called_once()

    def test_failed_provider_counts_and_no_fallback(self):
        groq_transport = Mock(return_value=groq_fixture("ORBIT"))
        groq = Groq(groq_transport, self.enterContext(TemporaryFile("w+")))
        self.install(self.provider(), groq)
        self.transport.side_effect = Failure(
            "rate_limit", input_tokens=8, output_tokens=0
        )
        with self.assertRaisesRegex(Failure, "rate_limit"):
            self.send((GEMINI, GROQ))
        self.assertEqual(
            list(
                Usage.objects.values_list(
                    "provider", "reported_input", "reported_output"
                )
            ),
            [("Gemini", 8, 0)],
        )
        self.assertIn("Gemini", Gate.objects.get().circuits)
        groq_transport.assert_not_called()

    def test_unknown_timeout_is_not_refunded(self):
        self.install(self.provider())
        self.transport.side_effect = TimeoutError
        with self.assertRaisesRegex(Failure, "timeout"):
            self.send()
        row = Usage.objects.get()
        self.assertTrue(row.charged)
        self.assertIsNone(row.reported_input)
        self.assertIsNone(row.reported_output)
        self.transport.assert_called_once()

    def test_opaque_signature_is_discarded_and_tools_are_refused(self):
        from .gemini import parse

        response = fixture("ORBIT")
        part = response["candidates"][0]["content"]["parts"][0]
        part.update(thoughtSignature="opaque", thought=False)
        self.assertEqual(parse(response, "basic", {}, 400).value, "ORBIT")
        part["thought"] = True
        with self.assertRaisesRegex(Failure, "malformed"):
            parse(response, "basic", {}, 400)
        part["thought"] = False
        part["functionCall"] = {"name": "unapproved"}
        with self.assertRaisesRegex(Failure, "malformed"):
            parse(response, "basic", {}, 400)

    def test_pre_dispatch_selection_and_groq_default(self):
        gemini = self.provider()
        self.install(gemini)
        self.assertEqual(acceptance_routes("structured"), (GEMINI,))
        self.assertEqual(acceptance_routes("image"), ())
        self.transport.return_value = fixture("ORBIT")
        self.assertEqual(self.send((GROQ, GEMINI)), ("ORBIT", GEMINI))
        groq = Groq(Mock(), self.enterContext(TemporaryFile("w+")))
        self.install(gemini, groq)
        self.assertEqual(acceptance_routes("text"), (GROQ, GEMINI))
        self.assertEqual(acceptance_routes("text", GEMINI), (GEMINI, GROQ))
        self.assertIn("pdf", PROFILES[GEMINI].input_modalities)
        self.assertNotIn("image", GEMINI.capabilities)

    def test_privacy_and_unapproved_models(self):
        self.install(self.provider())
        for classification in (
            None,
            DataClass.PRIVATE,
            DataClass.PUBLIC_ACADEMIC,
            DataClass.RESTRICTED,
            DataClass.SENSITIVE,
        ):
            with self.assertRaisesRegex(Failure, "denied"):
                self.send(data_class=classification)
        with self.assertRaisesRegex(Failure, "denied"):
            dispatch(
                self.u,
                "Reviewed",
                "summary",
                "text",
                {"step": "basic"},
                (GEMINI,),
                data_class=DataClass.SYNTHETIC,
            )
        with self.assertRaisesRegex(Failure, "unapproved"):
            self.send((Model("Gemini", "unreviewed", "1", ("text",)),))
        with self.assertRaisesRegex(Failure, "unavailable"):
            self.send(latency_budget=1)
        with (
            self.settings(ORBIT_AI_STOP=True),
            self.assertRaisesRegex(Failure, "disabled"),
        ):
            self.send()
        self.transport.assert_not_called()

    def test_per_provider_quota_and_global_limit(self):
        groq = Groq(
            Mock(return_value=groq_fixture("ORBIT")),
            self.enterContext(TemporaryFile("w+")),
        )
        self.install(self.provider(), groq)
        self.transport.return_value = fixture("ORBIT")
        with self.settings(ORBIT_AI_LIMITS={"provider_daily": 1, "daily": 2}):
            self.send((GROQ,))
            self.send()
            with self.assertRaisesRegex(Failure, "quota"):
                self.send((GEMINI, GROQ))
        self.assertEqual(Usage.objects.filter(charged=True).count(), 2)
        self.transport.assert_called_once()

    def test_rag_context_and_cache_isolation(self):
        doc = sample(self.staff, ("# Fixture\n" + PASSAGE).encode())
        index_document(self.staff, doc)
        options = dict(method="semantic", code=doc.code, limit=1, language="English")
        offline = answer(self.u, "Demo", QUERY, **options)
        self.assertEqual(offline["answer"], PASSAGE)
        self.install(self.provider(("rag",)))
        self.transport.return_value = fixture(
            json.dumps({"answer": PASSAGE, "citations": ["C1"]})
        )
        self.assertEqual(answer(self.u, "Demo", QUERY, **options)["status"], "denied")
        self.assertEqual(
            answer(
                self.u, "Reviewed", QUERY, data_class=DataClass.SYNTHETIC, **options
            )["status"],
            "insufficient",
        )
        result = answer(
            self.u, "Demo", QUERY, data_class=DataClass.SYNTHETIC, **options
        )
        self.assertEqual(result["model"], GEMINI.identity)
        self.assertEqual(result["citations"][0]["id"], str(doc.chunks.get().pk))
        raw = self.transport.call_args.args[0]
        self.assertNotIn(b"context", raw)
        self.assertNotIn(self.u.username.encode(), raw)
        self.assertFalse(Usage.objects.filter(provider="Gemini", cached=True).exists())
        self.transport.assert_called_once()

    def test_wrong_citation_stays_rejected(self):
        doc = sample(self.staff, ("# Fixture\n" + PASSAGE).encode())
        index_document(self.staff, doc)
        self.install(self.provider(("rag",)))
        self.transport.return_value = fixture(
            json.dumps({"answer": PASSAGE, "citations": ["C2"]})
        )
        result = answer(
            self.u,
            "Demo",
            QUERY,
            data_class=DataClass.SYNTHETIC,
            method="semantic",
            code=doc.code,
            limit=1,
        )
        self.assertEqual(result["status"], "citation")
        self.assertEqual(Usage.objects.get(provider="Gemini").reported_output, 30)

    def test_credential_and_transport_guards(self):
        canary = "x" * 32
        with patch(
            "intelligence.gemini.read_private_config",
            return_value={
                "ORBIT_GEMINI_MODEL": GEMINI.name,
                "ORBIT_GEMINI_ENABLED": "0",
                "ORBIT_GEMINI_API_KEY": canary,
            },
        ):
            self.assertEqual(read_key(), canary)
        raw = request_body("basic", "text", {"step": "basic"}, 400)
        with patch("intelligence.gemini.http.client.HTTPSConnection") as conn:
            with self.assertRaisesRegex(Failure, "disabled"):
                _post(raw, 1)
            conn.assert_not_called()
            with (
                patch("intelligence.gemini.LIVE_AUTHORIZED", True),
                patch("intelligence.gemini.read_key", return_value=canary),
                patch.dict("os.environ", {"ORBIT_AI_STOP": "0"}),
            ):
                response = conn.return_value.getresponse.return_value
                response.status = 429
                response.read.return_value = json.dumps(fixture("ORBIT")).encode()
                with self.assertRaisesRegex(Failure, "rate_limit") as exc:
                    _post(raw, 1)
                self.assertEqual(
                    (exc.exception.input_tokens, exc.exception.output_tokens), (80, 30)
                )
                response.status = 200
                response.read.return_value = json.dumps(fixture(canary)).encode()
                with self.assertRaisesRegex(Failure, "malformed") as exc:
                    _post(raw, 1)
                self.assertNotIn(canary, str(exc.exception))
                self.assertEqual(exc.exception.output_tokens, 30)
                self.assertEqual(
                    conn.call_args.args[0], "generativelanguage.googleapis.com"
                )
        self.assertFalse(
            next(p for p in availability() if p["provider"] == "Gemini")["available"]
        )

    def test_image_fixture_and_exact_allowlist(self):
        import base64
        import struct
        import zlib

        from .gemini import image_fixture, parse

        png = image_fixture()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertLess(len(png), 4096)
        self.assertEqual(
            struct.unpack(">IIBBBBB", png[16:29]), (256, 256, 8, 2, 0, 0, 0)
        )
        length = struct.unpack(">I", png[33:37])[0]
        self.assertEqual(png[37:41], b"IDAT")
        pixels = zlib.decompress(png[41 : 41 + length])
        self.assertEqual(len(pixels), 256 * 769)
        self.assertEqual(pixels[1:4], b"\xff\xff\xff")
        center = 128 * 769 + 1 + 128 * 3
        self.assertEqual(pixels[center : center + 3], b"\x00\x00\xff")
        payload = {"step": "image"}
        raw = request_body("image", "structured", payload, 400)
        inline = json.loads(raw)["contents"][0]["parts"][1]["inlineData"]
        self.assertEqual(inline["mimeType"], "image/png")
        self.assertEqual(base64.b64decode(inline["data"], validate=True), png)
        with self.assertRaisesRegex(Failure, "denied"):
            request_body("image", "structured", payload | {"data": "external"}, 400)
        with (
            patch("intelligence.gemini.LIVE_AUTHORIZED", True),
            patch("intelligence.gemini.http.client.HTTPSConnection") as conn,
            patch.dict("os.environ", {"ORBIT_AI_STOP": "0"}),
        ):
            with self.assertRaisesRegex(Failure, "denied"):
                _post(raw.replace(inline["data"].encode(), b"AAAA"), 1)
            conn.assert_not_called()
        self.assertEqual(
            parse(
                fixture('{"shape":"square","color":"blue"}'), "image", payload, 400
            ).value,
            {"shape": "square", "color": "blue"},
        )
        with self.assertRaisesRegex(Failure, "unsupported"):
            parse(fixture('{"shape":"circle","color":"blue"}'), "image", payload, 400)

    def test_full_four_slot_mock_runner(self):
        from .gemini_live import exercise

        document = sample(
            self.staff, ("# Fixture\n" + PASSAGE + "\n\nUnrelated.").encode()
        )
        index_document(self.staff, document)
        self.transport.side_effect = [
            fixture("ORBIT"),
            fixture('{"answer":"blue"}'),
            fixture(json.dumps({"answer": PASSAGE, "citations": ["C1"]})),
            fixture('{"shape":"square","color":"blue"}'),
        ]
        provider = Gemini(self.transport, self.journal)
        results = exercise(provider, self.u, document)
        self.assertEqual(
            [step for step, _ in results], ["basic", "json", "rag", "image"]
        )
        self.assertEqual(self.transport.call_count, 4)
        with self.assertRaisesRegex(Failure, "quota"):
            provider.invoke("text", {"step": "basic"}, timeout=1, max_output=400)
        self.journal.seek(0)
        rows = [json.loads(line) for line in self.journal]
        self.assertEqual(sum(r.get("reserved_input", 0) for r in rows), 5000)
        self.assertEqual(sum(r.get("reserved_output", 0) for r in rows), 1600)
        self.assertEqual(
            Usage.objects.filter(provider="Gemini", status="ok").count(), 4
        )

    def test_runner_aborts_on_first_rejected_reply(self):
        from .gemini_live import exercise

        document = sample(self.staff, ("# Fixture\n" + PASSAGE).encode())
        index_document(self.staff, document)
        self.transport.return_value = fixture("invalid")
        with self.assertRaisesRegex(Failure, "unsupported"):
            exercise(Gemini(self.transport, self.journal), self.u, document)
        self.transport.assert_called_once()
        row = Usage.objects.get(provider="Gemini")
        self.assertEqual(
            (row.status, row.reported_input, row.reported_output),
            ("unsupported", 80, 30),
        )
