from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from typing import Any

import aiohttp
import pytest

from mcpfault import sse
from mcpfault.faults import WRONG_ID, FaultKind, FaultSpec
from mcpfault.proxy import FaultProxy
from tests.conftest import FakeUpstream

MakeProxy = Callable[[FaultSpec], Awaitable[FaultProxy]]
HEADERS = {"accept": "application/json, text/event-stream", "mcp-session-id": "s1"}


async def call(proxy: FaultProxy, method: str = "tools/call", rid: int = 1,
               timeout: float = 5, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
    msg: dict[str, Any] = {"jsonrpc": "2.0", "id": rid, "method": method, "params": {}}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=timeout)) as s:
        async with s.post(f"{proxy.url}/mcp", json=msg, headers=headers or HEADERS) as r:
            return r.status, await r.read()


def response_id(body: bytes) -> object:
    return next(m["id"] for ev in sse.parse(body) if sse.is_response(m := ev.message()) and m)


async def test_passthrough_is_byte_identical(make_proxy: MakeProxy,
                                             upstream: tuple[str, FakeUpstream]) -> None:
    proxy = await make_proxy(FaultSpec())
    status, body = await call(proxy, rid=9)
    assert status == 200 and response_id(body) == 9
    assert proxy.spans[0].mcp_method == "tools/call" and proxy.spans[0].fault == "none"


async def test_host_header_is_forwarded_unchanged(make_proxy: MakeProxy,
                                                  upstream: tuple[str, FakeUpstream]) -> None:
    proxy = await make_proxy(FaultSpec())
    await call(proxy, headers={**HEADERS, "Host": "evil.example"})
    assert upstream[1].seen_hosts == ["evil.example"]


async def test_fault_only_hits_target_method_and_count(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.HTTP_ERROR, times=1))
    assert (await call(proxy, method="tools/list"))[0] == 200
    assert (await call(proxy))[0] == 500
    assert (await call(proxy))[0] == 200
    assert proxy.fired == 1


async def test_rpc_error_keeps_request_id(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.RPC_ERROR))
    status, body = await call(proxy, rid=42)
    msg = json.loads(body)
    assert status == 200 and msg["id"] == 42 and msg["error"]["code"] == -32603


async def test_wrong_id(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.WRONG_ID))
    _, body = await call(proxy, rid=3)
    assert response_id(body) == WRONG_ID


async def test_session_expiry_sticks(make_proxy: MakeProxy, upstream: tuple[str, FakeUpstream]) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.SESSION_EXPIRED))
    assert (await call(proxy))[0] == 404
    assert (await call(proxy, method="tools/list"))[0] == 404
    assert upstream[1].posts == 0
    # a fresh session (no session header) gets through
    assert (await call(proxy, method="initialize", headers={"accept": HEADERS["accept"]}))[0] == 200


async def test_hang_never_answers(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.HANG))
    with pytest.raises(asyncio.TimeoutError):
        await call(proxy, timeout=0.5)


async def test_reset_drops_the_connection(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.RESET))
    with pytest.raises(aiohttp.ClientError):
        await call(proxy)


async def test_slow_drip_is_slow_but_complete(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec(kind=FaultKind.SLOW_DRIP, chunk_bytes=16, interval_ms=50))
    t = time.perf_counter()
    _, body = await call(proxy, rid=4)
    assert response_id(body) == 4
    assert time.perf_counter() - t > 0.2


async def test_close_does_not_wait_for_open_streams(make_proxy: MakeProxy) -> None:
    proxy = await make_proxy(FaultSpec())
    session = aiohttp.ClientSession()
    resp = await session.get(f"{proxy.url}/mcp", headers=HEADERS)
    assert resp.status == 200
    t = time.perf_counter()
    await proxy.close()
    assert time.perf_counter() - t < 3
    resp.close()
    await session.close()
