from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
from aiohttp import web

from mcpfault.faults import FaultSpec
from mcpfault.proxy import FaultProxy

PRIMING = b"id: ev-0\nretry: 5000\ndata: \n\n"


def sse_response(msg_id: object) -> bytes:
    body = {"jsonrpc": "2.0", "id": msg_id, "result": {"content": [{"type": "text", "text": "hi"}]}}
    return PRIMING + b"event: message\nid: ev-1\ndata: " + json.dumps(body).encode() + b"\n\n"


class FakeUpstream:
    """A tiny stand-in for an MCP server: answers every POST over SSE."""

    def __init__(self) -> None:
        self.seen_hosts: list[str] = []
        self.posts = 0

    async def handle(self, req: web.Request) -> web.StreamResponse:
        self.seen_hosts.append(req.headers.get("Host", ""))
        if req.method == "GET":
            resp = web.StreamResponse(headers={"content-type": "text/event-stream"})
            await resp.prepare(req)
            await asyncio.sleep(3600)  # a listen stream that never ends
            return resp
        self.posts += 1
        msg = await req.json()
        return web.Response(body=sse_response(msg.get("id")),
                            headers={"content-type": "text/event-stream", "mcp-session-id": "s1"})


@pytest.fixture
async def upstream() -> AsyncIterator[tuple[str, FakeUpstream]]:
    fake = FakeUpstream()
    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", fake.handle)
    runner = web.AppRunner(app, shutdown_timeout=0.5)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
    yield f"http://127.0.0.1:{port}", fake
    await runner.cleanup()


@pytest.fixture
async def make_proxy(
    upstream: tuple[str, FakeUpstream],
) -> AsyncIterator[Callable[[FaultSpec], Awaitable[FaultProxy]]]:
    proxies: list[FaultProxy] = []

    async def make(spec: FaultSpec) -> FaultProxy:
        p = FaultProxy(upstream[0], spec)
        await p.start()
        proxies.append(p)
        return p

    yield make
    for p in proxies:
        await p.close()
