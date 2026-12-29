"""Bounded reservations for offline and isolated synthetic calls."""

import json
import math
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from datetime import UTC, timedelta
from time import monotonic

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from .models import Gate, Usage
from .providers import (
    EXTERNAL,
    GEMINI,
    GROQ,
    PROFILES,
    DataClass,
    Failure,
    Reply,
    acceptance_routes,
    enabled,
    resolve,
)

POLICY = "offline-1"
LIMITS = dict(
    daily=120,
    monthly=1500,
    user_daily=40,
    user_monthly=400,
    provider_monthly=1200,
    model_monthly=1000,
    provider_daily=100,
    model_daily=80,
    minute=20,
    input=16000,
    output=4096,
    parallel=2,
    timeout=5,
    retries=1,
    failures=2,
    cooldown=60,
)
POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="orbit-offline")
PURPOSES = {
    "explain",
    "doubt",
    "numerical",
    "summary",
    "mistake",
    "revision",
    "candidate",
    "planning",
    "index",
    "search",
}


def limits():
    rules = LIMITS | settings.ORBIT_AI_LIMITS
    if set(rules) != set(LIMITS) or any(
        type(v) is not int or v < 0 or v > LIMITS[k] for k, v in rules.items()
    ):
        raise Failure("policy")
    return rules


def units(value):
    # UTF-8 byte count is a conservative local estimate for these fixtures.
    return len(
        json.dumps(
            value, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
    )


def validate_owner(owner, workspace, purpose):
    if not owner.is_active or not owner.pk or purpose not in PURPOSES:
        raise Failure("denied")
    if workspace == "Preview":
        from study.preview import can_use_preview

        if (
            not can_use_preview(owner)
            or purpose not in {"search", "explain", "mistake", "revision", "planning"}
        ):
            raise Failure("denied")
    elif workspace not in ("Reviewed", "Demo"):
        raise Failure("denied")
    if purpose in {"candidate", "index"} and not owner.is_staff:
        raise Failure("denied")


@transaction.atomic
def reserve(owner, workspace, model, purpose, size, retry, rules):
    gate, _ = Gate.objects.select_for_update().get_or_create(pk=1)
    now = timezone.now().astimezone(UTC)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    circuit = gate.circuits.get(model.provider, {})
    common = dict(
        owner=owner,
        provider=model.provider,
        model=model.identity,
        workspace=workspace,
        purpose=purpose,
        policy={
            GROQ: "synthetic-5a3",
            GEMINI: "synthetic-5a5",
        }.get(model, POLICY),
        estimated_input=size,
        retry=retry,
    )
    start_month = day.replace(day=1)
    recent = now - timedelta(minutes=1)
    daily = Q(created__gte=day)
    monthly = Q(created__gte=start_month)
    provider = Q(provider=model.provider)
    scoped = provider & Q(model=model.identity)
    scopes = {
        "daily": daily,
        "monthly": monthly,
        "user_daily": daily & Q(owner=owner),
        "user_monthly": monthly & Q(owner=owner),
        "provider_daily": daily & provider,
        "provider_monthly": monthly & provider,
        "model_daily": daily & scoped,
        "model_monthly": monthly & scoped,
        "minute": provider & Q(created__gte=recent),
        "parallel": Q(status="reserved", created__gte=now - timedelta(seconds=30)),
    }
    # One aggregate while holding the gate, including windows spanning a month boundary.
    usage = Usage.objects.filter(
        charged=True, created__gte=min(recent, start_month)
    ).aggregate(**{key: Count("pk", filter=scope) for key, scope in scopes.items()})
    status = "reserved"
    if circuit.get("until", 0) > now.timestamp():
        status = "cooldown"
    elif usage.pop("parallel") >= rules["parallel"]:
        status = "busy"
    elif any(n >= rules[k] for k, n in usage.items()):
        status = "quota"
    alert = any((n + 1) * 5 >= rules[k] * 4 for k, n in usage.items())
    return Usage.objects.create(
        **common,
        created=now,
        status=status,
        charged=status == "reserved",
        alert=alert or status != "reserved",
        cost_inr=None if model in EXTERNAL else 0,
    )


def token_count(value):
    # Usage columns are nullable positive integers on both backends.
    return value if type(value) is int and 0 <= value <= 2_147_483_647 else None


@transaction.atomic
def finish(row, status, start, rules, reply=None):
    gate = Gate.objects.select_for_update().get(pk=1)
    # Serialize the transition with reservations. A duplicate callback may
    # neither rewrite a terminal outcome nor advance its circuit twice.
    row = Usage.objects.select_for_update().get(pk=row.pk)
    if not row.charged or row.status != "reserved":
        return
    row.latency_ms = max(0, int((monotonic() - start) * 1000))
    row.status = status
    if isinstance(reply, (Failure, Reply)):
        row.reported_input = token_count(reply.input_tokens)
        row.reported_output = token_count(reply.output_tokens)
    if status == "ok" and isinstance(reply, Reply):
        row.estimated_output = units(reply.value)
    # The hosted runtime may finalize a reservation but cannot reassign it
    # or reset the owner's quota accounting columns.
    row.save(
        update_fields=[
            "status",
            "latency_ms",
            "reported_input",
            "reported_output",
            "estimated_output",
        ]
    )
    prev = gate.circuits.get(row.provider, {})
    if status == "ok":
        if prev.get("until", 0) <= timezone.now().timestamp():
            gate.circuits.pop(row.provider, None)
    else:
        failures = prev.get("failures", 0) + 1
        until = (
            timezone.now().timestamp() + rules["cooldown"]
            if status == "rate_limit" or failures >= rules["failures"]
            else 0
        )
        gate.circuits[row.provider] = dict(failures=failures, until=until)
    gate.save(update_fields=["circuits"])


def validate_reply(reply, capability, model, payload, rules):
    if not isinstance(reply, Reply) or any(
        n is not None and (type(n) is not int or not 0 <= n <= 10**8)
        for n in (reply.input_tokens, reply.output_tokens)
    ):
        raise Failure("malformed")
    data = reply.value
    if capability == "embed":
        if (
            not isinstance(data, list)
            or len(data) != len(payload["texts"])
            or any(
                not isinstance(v, list)
                or len(v) != model.dimensions
                or any(type(n) not in (int, float) or not math.isfinite(n) for n in v)
                or not 0.999 <= math.hypot(*v) <= 1.001
                for v in data
            )
        ):
            raise Failure("malformed")
    elif units(data) > rules["output"] or (reply.output_tokens or 0) > rules["output"]:
        raise Failure("output_limit")
    elif (
        capability == "structured"
        and not isinstance(data, dict)
        or capability == "text"
        and not isinstance(data, str)
    ):
        raise Failure("malformed")


def dispatch(
    owner,
    workspace,
    purpose,
    capability,
    payload,
    models,
    validate=None,
    *,
    data_class=None,
    latency_budget=None,
):
    validate_owner(owner, workspace, purpose)
    base_rules = limits()
    if latency_budget is not None and (
        type(latency_budget) is not int or latency_budget <= 0
    ):
        raise Failure("invalid")
    models = tuple(models)
    external = any(model in EXTERNAL for model in models)
    if external:
        # Legacy Groq callers are fixed-fixture smoke runners. New callers
        # must explicitly classify their request; the web never sets this.
        if data_class is None and models == (GROQ,):
            data_class = DataClass.SYNTHETIC
        if (
            workspace != "Demo"
            or data_class != DataClass.SYNTHETIC
            or purpose not in {"summary", "explain"}
            or any(model not in EXTERNAL for model in models)
            or (len(models) > 1 and len(set(models)) != len(models))
        ):
            raise Failure("denied")
    if not isinstance(payload, dict) or capability not in (
        "embed",
        "text",
        "structured",
    ):
        raise Failure("invalid")
    if capability == "embed":
        texts = payload.get("texts")
        if (
            not isinstance(texts, list)
            or not 1 <= len(texts) <= 8
            or not all(isinstance(t, str) and t.strip() for t in texts)
        ):
            raise Failure("input_limit")
    try:
        size = units(payload)
    except (TypeError, ValueError, OverflowError):
        raise Failure("invalid") from None
    if size > base_rules["input"]:
        raise Failure("input_limit")
    last = "unavailable"
    installed = acceptance_routes(capability) if external else ()
    if external and not any(model in installed for model in models):
        raise Failure("unavailable")
    for model in models[:2]:
        rules = base_rules.copy()
        if external:
            profile = PROFILES[model]
            if (
                model not in installed
                or not profile.free_published
                or data_class not in profile.allowed_data
                or size > min(profile.context_tokens, 16000)
                or latency_budget is not None
                and latency_budget < profile.timeout_seconds
            ):
                continue
            rules.update(retries=0, failures=1, timeout=profile.timeout_seconds)
            if "timeout" in settings.ORBIT_AI_LIMITS:
                rules["timeout"] = min(rules["timeout"], base_rules["timeout"])
            for cap in (
                "minute",
                "model_daily",
                "model_monthly",
                "provider_daily",
                "provider_monthly",
            ):
                rules[cap] = min(profile.requests, rules[cap])
        try:
            provider = resolve(model, capability)
        except Failure as exc:
            if exc.code != "unavailable":
                raise
            continue
        for retry in range(rules["retries"] + 1):
            row = reserve(owner, workspace, model, purpose, size, retry, rules)
            if not row.charged:
                last = row.status
                if external:
                    raise Failure(last)
                break
            start = monotonic()
            reply = None
            try:
                if not enabled():
                    raise Failure("disabled")
                if external:
                    # The bounded HTTP transport owns its timeout. Do not
                    # abandon a worker still writing to the durable journal.
                    reply = provider.invoke(
                        capability,
                        payload,
                        timeout=rules["timeout"],
                        max_output=min(400, rules["output"]),
                    )
                else:
                    job = POOL.submit(
                        provider.invoke,
                        capability,
                        payload,
                        timeout=rules["timeout"],
                        max_output=rules["output"],
                    )
                    try:
                        reply = job.result(timeout=rules["timeout"])
                    except TimeoutError:
                        job.cancel()
                        raise
                validate_reply(reply, capability, model, payload, rules)
                if validate:
                    validate(reply.value)
            except TimeoutError:
                last = "timeout"
            except Failure as exc:
                if reply is None:
                    reply = exc
                last = (
                    exc.code
                    if exc.code
                    in {
                        "timeout",
                        "rate_limit",
                        "malformed",
                        "citation",
                        "unsupported",
                        "output_limit",
                        "disabled",
                        "temporary",
                        "auth",
                        "billing",
                        "denied",
                        "quota",
                        "transport",
                        "configuration",
                        "unavailable",
                        "usage",
                        "truncated",
                        "quote_mismatch",
                        "incomplete",
                        "schema",
                    }
                    else "failure"
                )
            except (TypeError, ValueError, OverflowError):
                last = "malformed"
            except Exception:
                last = "failure"
            else:
                finish(row, "ok", start, rules, reply)
                return reply.value, model
            finish(row, last, start, rules, reply)
            # A possibly consumed remote request never triggers another
            # provider. Only pre-dispatch unavailability permits selection.
            if external:
                raise Failure(last)
            if last in {
                "citation",
                "unsupported",
                "malformed",
                "output_limit",
                "disabled",
                "schema",
                "truncated",
                "quote_mismatch",
                "incomplete",
            }:
                raise Failure(last)
            if last not in {"timeout", "temporary"}:
                break
    raise Failure(last)
