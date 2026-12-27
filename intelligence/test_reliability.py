"""Synthetic reproductions of 5A.3 rejection codes, never replayed network data."""

import json
from tempfile import TemporaryFile
from time import monotonic
from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.db import transaction
from django.test import TestCase, TransactionTestCase, override_settings

from study.test_diagnostics import DiagnosticFixture

from .gateway import dispatch, finish, limits
from .groq import PASSAGE, QUERY, STEPS, Groq, parse
from .models import Gate, Usage
from .providers import GROQ, REGISTRY, TEXT, Failure, Reply, smoke_provider
from .test_groq import fixture

EVIDENCE = {"query": QUERY, "evidence": [{"id": "19", "quote": PASSAGE}]}


@override_settings(ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False)
class Accounting(DiagnosticFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.log = self.enterContext(TemporaryFile("w+"))
        self.transport = Mock()
        self.provider = Groq(self.transport, self.log)
        token = smoke_provider.set(self.provider)
        self.addCleanup(smoke_provider.reset, token)

    def send(self, step, response, validate=None):
        self.provider.count = STEPS.index(step)
        self.transport.return_value = response
        return dispatch(
            self.u,
            "Demo",
            "summary",
            "structured" if step in ("json", "rag") else "text",
            EVIDENCE if step == "rag" else {"step": step},
            (GROQ,),
            validate,
        )

    def rejected(self, step, response, category, counts=(100, 50)):
        with self.assertRaisesRegex(Failure, category):
            self.send(step, response)
        row = Usage.objects.get()
        self.assertTrue(row.charged)
        self.assertEqual(row.status, category)
        self.assertEqual((row.reported_input, row.reported_output), counts)
        self.transport.assert_called_once()

    def test_science_rejection_preserves_usage(self):
        self.rejected("science", fixture("Current is 3 A."), "unsupported")

    def test_rejected_alias_preserves_usage(self):
        text = json.dumps({"answer": PASSAGE, "citations": ["C7"]})
        self.rejected("rag", fixture(text), "citation")

    def test_application_validator_rejects_after_provider_reply(self):
        def refuse(_):
            raise Failure("unsupported")

        with self.assertRaisesRegex(Failure, "unsupported"):
            self.send("basic", fixture("ORBIT"), refuse)
        self.assertEqual(Usage.objects.get().reported_input, 100)

    def test_contradictory_science_cannot_pass_on_substring(self):
        with self.assertRaisesRegex(Failure, "unsupported"):
            parse(fixture("Not 2 A, the current is 9 A."), "science", {}, 400)

    def test_invalid_json_still_metered(self):
        self.rejected("json", fixture('{"answer":'), "schema")

    def test_duplicate_keys_are_not_normalized(self):
        self.rejected("json", fixture('{"answer":"bad","answer":"blue"}'), "schema")

    def test_correct_alias_wrong_sentence(self):
        value = json.dumps({"citations": ["C1"], "answer": "Nine volts."})
        self.rejected("rag", fixture(value), "quote_mismatch")

    def test_truncated_reasoning_is_included_once(self):
        data = fixture("ORBIT")
        data["usage"]["completion_tokens_details"] = {"reasoning_tokens": 48}
        data["choices"][0]["finish_reason"] = "length"
        self.rejected("basic", data, "truncated")
        self.log.seek(0)
        reservation, usage, outcome = map(json.loads, self.log)
        self.assertEqual(reservation["reserved_output"], 400)
        self.assertEqual(
            usage, dict(step="basic", event="usage", input=100, output=50, reasoning=48)
        )
        self.assertEqual(outcome["status"], "truncated")

    def test_impossible_reasoning_count(self):
        data = fixture("ORBIT")
        data["usage"]["completion_tokens_details"] = {"reasoning_tokens": 51}
        self.rejected("basic", data, "usage")

    def test_partial_usage(self):
        self.rejected(
            "basic",
            {
                "model": GROQ.name,
                "usage": {"prompt_tokens": 21, "completion_tokens": False},
            },
            "usage",
            (21, None),
        )

    def test_malformed_envelope(self):
        self.rejected("basic", fixture("ORBIT") | {"choices": []}, "malformed")

    def test_provider_error_and_explicit_zero(self):
        self.transport.side_effect = Failure(
            "rate_limit", input_tokens=17, output_tokens=0
        )
        self.rejected("basic", None, "rate_limit", (17, 0))

    def test_timeout_does_not_refund_or_retry(self):
        self.transport.side_effect = TimeoutError
        self.rejected("basic", None, "timeout", (None, None))
        row = Usage.objects.get()
        self.assertIsNone(row.cost_inr)
        finish(row, "ok", monotonic(), limits(), Reply("ORBIT", 10, 2))
        row.refresh_from_db()
        self.assertEqual(row.status, "timeout")
        self.assertIsNone(row.reported_input)
        self.assertIsNone(row.reported_output)
        self.assertEqual(Gate.objects.get().circuits[GROQ.provider]["failures"], 1)

    def test_each_offline_retry_has_one_charge(self):
        with patch.object(
            REGISTRY[TEXT.identity],
            "invoke",
            side_effect=[Failure("temporary", input_tokens=8), Reply("ok", 9, 3)],
        ):
            dispatch(self.u, "Demo", "summary", "text", {}, (TEXT,))
        self.assertEqual(
            list(
                Usage.objects.filter(charged=True)
                .order_by("pk")
                .values_list("retry", "status", "reported_input", "reported_output")
            ),
            [(0, "temporary", 8, None), (1, "ok", 9, 3)],
        )
        self.transport.assert_not_called()

    def test_disable_and_zero_quota_block_before_transport(self):
        with (
            self.settings(ORBIT_AI_STOP=True),
            self.assertRaisesRegex(Failure, "disabled"),
        ):
            self.send("basic", None)
        with (
            self.settings(ORBIT_AI_LIMITS={"provider_monthly": 0}),
            self.assertRaisesRegex(Failure, "quota"),
        ):
            self.send("basic", None)
        self.transport.assert_not_called()
        self.assertFalse(Usage.objects.get().charged)

    def test_new_science_contract(self):
        self.send("science", fixture("I = 6 V / 3 Ω = 2.0 A"))
        self.assertEqual(Usage.objects.get().reported_output, 50)
        self.assertNotIn(b"= 2 A", self.transport.call_args.args[0])
        for text, status in (
            ("2 A", "incomplete"),
            ("9 V / 3 ohm = 2 A", "unsupported"),
            ("I = 6 V / 3 ohm = 2.1 A", "unsupported"),
        ):
            with self.assertRaisesRegex(Failure, status):
                parse(fixture(text), "science", {"step": "science"}, 400)

    def test_rag_schema_and_binding(self):
        value, _ = self.send(
            "rag", fixture(json.dumps({"answer": PASSAGE, "citations": ["C1"]}))
        )
        self.assertEqual(value, {"answer": PASSAGE, "citations": ["19"]})
        raw = json.loads(self.transport.call_args.args[0])
        schema = raw["response_format"]["json_schema"]["schema"]
        self.assertEqual(schema["properties"]["citations"]["items"]["enum"], ["C1"])

    def test_two_slot_retest_guard_with_mock(self):
        provider = Groq(
            Mock(
                side_effect=[
                    fixture("I = 6 V / 3 ohm = 2 A"),
                    fixture(json.dumps({"answer": PASSAGE, "citations": ["C1"]})),
                ]
            ),
            self.enterContext(TemporaryFile("w+")),
            steps=("science", "rag"),
        )
        self.assertEqual(
            provider.invoke(
                "text", {"step": "science"}, timeout=1, max_output=400
            ).value,
            "I = 6 V / 3 ohm = 2 A",
        )
        self.assertEqual(
            provider.invoke("structured", EVIDENCE, timeout=1, max_output=400).value,
            {"answer": PASSAGE, "citations": ["19"]},
        )
        with self.assertRaisesRegex(Failure, "quota"):
            provider.invoke("text", {"step": "basic"}, timeout=1, max_output=400)
        self.assertEqual(provider.transport.call_count, 2)


@override_settings(ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False)
class Durability(TransactionTestCase):
    def test_rejection_commits_before_failure_propagates(self):
        owner = User.objects.create_user("fixture-meter")
        log = self.enterContext(TemporaryFile("w+"))
        provider = Groq(Mock(return_value=fixture("incorrect")), log)
        token = smoke_provider.set(provider)
        self.addCleanup(smoke_provider.reset, token)
        self.assertTrue(transaction.get_autocommit())
        with self.assertRaisesRegex(Failure, "unsupported"):
            dispatch(owner, "Demo", "summary", "text", {"step": "basic"}, (GROQ,))
        row = Usage.objects.get()
        self.assertEqual(
            (row.status, row.reported_input, row.reported_output),
            ("unsupported", 100, 50),
        )
        self.assertTrue(transaction.get_autocommit())
