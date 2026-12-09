from mcpfault import sse
from tests.conftest import sse_response


def test_parse_finds_priming_and_message_events() -> None:
    events = sse.parse(sse_response(7))
    assert len(events) == 2
    assert events[0].data == ""
    msg = events[1].message()
    assert msg is not None and msg["id"] == 7
    assert sse.is_response(msg)


def test_round_trip_is_stable() -> None:
    once = sse.encode(sse.parse(sse_response(1)))
    assert sse.encode(sse.parse(once)) == once


def test_crlf_and_multiline_data() -> None:
    raw = b"data: {\"a\":\r\ndata: 1}\r\n\r\n"
    (ev,) = sse.parse(raw)
    assert ev.data == '{"a":\n1}'
    assert ev.message() == {"a": 1}


def test_requests_and_notifications_are_not_responses() -> None:
    assert not sse.is_response({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert not sse.is_response({"jsonrpc": "2.0", "method": "notifications/progress"})
    assert not sse.is_response(None)
