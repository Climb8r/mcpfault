import json

import pytest

from mcpfault import sse
from mcpfault.faults import WRONG_ID, FaultKind, FaultSpec, transform
from tests.conftest import sse_response

SSE = "text/event-stream"


def response_messages(body: bytes) -> list[dict[str, object]]:
    return [m for ev in sse.parse(body) if (m := ev.message()) and sse.is_response(m)]


def test_wrong_id_only_touches_the_response() -> None:
    out = transform(FaultKind.WRONG_ID, sse_response(3), SSE, FaultSpec())
    (msg,) = response_messages(out)
    assert msg["id"] == WRONG_ID
    assert sse.parse(out)[0].fields == sse.parse(sse_response(3))[0].fields


def test_wrong_id_on_plain_json_body() -> None:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {}}).encode()
    out = json.loads(transform(FaultKind.WRONG_ID, body, "application/json", FaultSpec()))
    assert out["id"] == WRONG_ID


def test_duplicate_sends_the_response_twice() -> None:
    out = transform(FaultKind.DUPLICATE, sse_response(2), SSE, FaultSpec())
    assert [m["id"] for m in response_messages(out)] == [2, 2]


def test_truncate_halves_the_body() -> None:
    body = sse_response(1)
    assert len(transform(FaultKind.TRUNCATE, body, SSE, FaultSpec())) == len(body) // 2


def test_malformed_json_is_not_parseable() -> None:
    out = transform(FaultKind.MALFORMED_JSON, sse_response(1), SSE, FaultSpec())
    data = sse.parse(out)[1].data
    with pytest.raises(ValueError):
        json.loads(data)


def test_invalid_jsonrpc_has_neither_result_nor_error() -> None:
    out = transform(FaultKind.INVALID_JSONRPC, sse_response(5), SSE, FaultSpec())
    assert sse.parse(out)[1].message() == {"jsonrpc": "2.0", "id": 5}


def test_oversized_result_has_requested_size() -> None:
    out = transform(FaultKind.OVERSIZED, sse_response(1), SSE, FaultSpec(size_bytes=4096))
    (msg,) = response_messages(out)
    assert len(msg["result"]["content"][0]["text"]) == 4096  # type: ignore[index]


def test_spec_from_dict_validates_kind() -> None:
    assert FaultSpec.from_dict({"kind": "hang", "times": None}).times is None
    with pytest.raises(ValueError):
        FaultSpec.from_dict({"kind": "nope"})
