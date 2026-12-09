"""Fault definitions and the pure body transforms behind them."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from . import sse


class FaultKind(StrEnum):
    NONE = "none"
    LATENCY = "latency"
    HTTP_ERROR = "http_error"
    RPC_ERROR = "rpc_error"
    HANG = "hang"
    RESET = "reset"
    TRUNCATE = "truncate"
    WRONG_ID = "wrong_id"
    DUPLICATE = "duplicate"
    MALFORMED_JSON = "malformed_json"
    INVALID_JSONRPC = "invalid_jsonrpc"
    SLOW_DRIP = "slow_drip"
    OVERSIZED = "oversized"
    SESSION_EXPIRED = "session_expired"


# Faults that need the whole upstream response before they can act.
BODY_FAULTS = {
    FaultKind.TRUNCATE,
    FaultKind.WRONG_ID,
    FaultKind.DUPLICATE,
    FaultKind.MALFORMED_JSON,
    FaultKind.INVALID_JSONRPC,
    FaultKind.OVERSIZED,
    FaultKind.SLOW_DRIP,
}


@dataclass(frozen=True)
class FaultSpec:
    """What to break and when.

    `method` limits the fault to one JSON-RPC method (None means any POST).
    `times` is how many matching requests get the fault; None means all of them.
    """

    kind: FaultKind = FaultKind.NONE
    method: str | None = "tools/call"
    times: int | None = 1
    delay_ms: int = 2000
    status: int = 500
    chunk_bytes: int = 16
    interval_ms: int = 400
    size_bytes: int = 2 * 1024 * 1024

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FaultSpec:
        d = dict(d)
        d["kind"] = FaultKind(d.get("kind", "none"))
        return cls(**d)


WRONG_ID = 987654321


def _rewrite_response(body: bytes, ctype: str, fn: Callable[[dict[str, Any]], str]) -> bytes:
    """Apply `fn` to the JSON-RPC response in a JSON or SSE body; `fn` returns new data."""
    if "text/event-stream" in ctype:
        events = sse.parse(body)
        for ev in events:
            msg = ev.message()
            if sse.is_response(msg):
                assert msg is not None
                ev.set_data(fn(msg))
        return sse.encode(events)
    try:
        msg = json.loads(body)
    except ValueError:
        return body
    return fn(msg).encode() if sse.is_response(msg) else body


def transform(kind: FaultKind, body: bytes, ctype: str, spec: FaultSpec) -> bytes:
    """Return the body a faulty server would have sent instead of `body`."""
    if kind is FaultKind.TRUNCATE:
        return body[: max(1, len(body) // 2)]
    if kind is FaultKind.WRONG_ID:
        return _rewrite_response(body, ctype, lambda m: json.dumps({**m, "id": WRONG_ID}))
    if kind is FaultKind.MALFORMED_JSON:
        return _rewrite_response(body, ctype, lambda m: json.dumps(m)[:-7] + "<<not json")
    if kind is FaultKind.INVALID_JSONRPC:
        # Valid JSON, but a response with neither `result` nor `error`.
        return _rewrite_response(body, ctype, lambda m: json.dumps({"jsonrpc": "2.0", "id": m["id"]}))
    if kind is FaultKind.OVERSIZED:
        filler = "x" * spec.size_bytes

        def bloat(m: dict[str, Any]) -> str:
            result = {"content": [{"type": "text", "text": filler}]}
            return json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": result})

        return _rewrite_response(body, ctype, bloat)
    if kind is FaultKind.DUPLICATE:
        if "text/event-stream" not in ctype:
            return body
        events = sse.parse(body)
        out: list[sse.Event] = []
        for ev in events:
            out.append(ev)
            if sse.is_response(ev.message()):
                out.append(sse.Event(list(ev.fields)))
        return sse.encode(out)
    return body
