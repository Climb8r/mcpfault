"""A reverse proxy for MCP Streamable HTTP that injects one fault on demand.

Everything that doesn't match the fault spec is streamed through untouched,
including long-lived GET streams. The client's Host header is forwarded as-is:
rewriting it would quietly switch off the upstream's DNS-rebinding check.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from aiohttp import ClientSession, ClientTimeout, web

from .faults import BODY_FAULTS, FaultKind, FaultSpec, transform
from .spans import Span

HOP_BY_HOP = {"content-length", "transfer-encoding", "connection", "content-encoding", "keep-alive"}
SESSION_HEADER = "mcp-session-id"

logging.getLogger("aiohttp.server").setLevel(logging.CRITICAL)


def _parse(body: bytes) -> tuple[str | None, Any]:
    try:
        msg = json.loads(body)
    except ValueError:
        return None, None
    if isinstance(msg, dict):
        return msg.get("method"), msg.get("id")
    return None, None


class FaultProxy:
    def __init__(self, upstream: str, spec: FaultSpec) -> None:
        self.upstream = upstream.rstrip("/")
        self.spec = spec
        self.spans: list[Span] = []
        self.fired = 0
        self._expired: set[str] = set()
        self._closing = asyncio.Event()
        self._tasks: set[asyncio.Task[Any]] = set()
        self._runner: web.AppRunner | None = None
        self._http: ClientSession | None = None
        self.port = 0

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    async def start(self, port: int = 0) -> None:
        self._http = ClientSession(timeout=ClientTimeout(total=None), auto_decompress=True)
        app = web.Application(client_max_size=256 * 1024 * 1024)
        app.router.add_route("*", "/{tail:.*}", self._handle)
        self._runner = web.AppRunner(app, access_log=None, handle_signals=False, shutdown_timeout=1.0)
        await self._runner.setup()
        site = web.TCPSite(self._runner, "127.0.0.1", port)
        await site.start()
        server = site._server
        assert server is not None
        self.port = server.sockets[0].getsockname()[1]  # type: ignore[attr-defined]

    async def close(self) -> None:
        self._closing.set()
        # Long-lived passthrough streams (e.g. a GET listen stream) never end on
        # their own, so cancel whatever is still in flight before shutting down.
        for task in list(self._tasks):
            task.cancel()
        if self._runner:
            await self._runner.cleanup()
        if self._http:
            await self._http.close()

    def _should_fire(self, http_method: str, mcp_method: str | None) -> bool:
        s = self.spec
        if s.kind is FaultKind.NONE or http_method != "POST":
            return False
        if s.method is not None and mcp_method != s.method:
            return False
        return s.times is None or self.fired < s.times

    async def _handle(self, req: web.Request) -> web.StreamResponse:
        task = asyncio.current_task()
        if task is not None:
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        return await self._handle_inner(req)

    async def _handle_inner(self, req: web.Request) -> web.StreamResponse:
        t0 = time.perf_counter()
        body = await req.read()
        mcp_method, rid = _parse(body) if body else (None, None)
        session = req.headers.get(SESSION_HEADER)
        fire = self._should_fire(req.method, mcp_method)
        if fire:
            self.fired += 1
        kind = self.spec.kind if fire else FaultKind.NONE
        span = Span(time.time(), req.method, mcp_method, rid, session, kind.value)
        self.spans.append(span)

        def finish(status: int | None, err: str | None = None) -> None:
            span.status, span.error_type = status, err
            span.duration_ms = round((time.perf_counter() - t0) * 1000, 2)

        if session and session in self._expired:
            finish(404, "session_expired")
            return web.Response(status=404, text="session not found")
        if kind is FaultKind.SESSION_EXPIRED:
            if session:
                self._expired.add(session)
            finish(404, "injected")
            return web.Response(status=404, text="session not found")
        if kind is FaultKind.HTTP_ERROR:
            finish(self.spec.status, "injected")
            return web.Response(status=self.spec.status, text="injected fault")
        if kind is FaultKind.RPC_ERROR:
            finish(200, "injected")
            err = {"code": -32603, "message": "injected internal error"}
            return web.json_response({"jsonrpc": "2.0", "id": rid, "error": err})
        if kind is FaultKind.RESET:
            finish(None, "injected")
            if req.transport is not None:
                req.transport.abort()
            return web.Response()
        if kind is FaultKind.HANG:
            await self._closing.wait()
            finish(None, "injected")
            return web.Response(status=504)
        if kind is FaultKind.LATENCY:
            await asyncio.sleep(self.spec.delay_ms / 1000)

        assert self._http is not None
        headers = {k: v for k, v in req.headers.items() if k.lower() not in HOP_BY_HOP}
        async with self._http.request(
            req.method, self.upstream + req.path_qs, headers=headers, data=body or None
        ) as up:
            out_headers = {k: v for k, v in up.headers.items() if k.lower() not in HOP_BY_HOP}
            if kind in BODY_FAULTS:
                raw = await up.read()
                # Off the event loop: an oversized body takes real CPU to rewrite,
                # and every other proxy in this process shares the loop.
                data = await asyncio.to_thread(
                    transform, kind, raw, up.headers.get("content-type", ""), self.spec)
                if kind is FaultKind.SLOW_DRIP:
                    return await self._drip(req, up.status, out_headers, data, finish)
                finish(up.status, "injected")
                return web.Response(status=up.status, body=data, headers=out_headers)
            resp = web.StreamResponse(status=up.status, headers=out_headers)
            await resp.prepare(req)
            try:
                async for chunk in up.content.iter_any():
                    await resp.write(chunk)
                await resp.write_eof()
            except (ConnectionResetError, RuntimeError):
                finish(up.status, "client_disconnected")
                return resp
            finish(up.status, "injected" if kind is not FaultKind.NONE else None)
            return resp

    async def _drip(self, req: web.Request, status: int, headers: dict[str, str],
                    data: bytes, finish: Any) -> web.StreamResponse:
        resp = web.StreamResponse(status=status, headers=headers)
        await resp.prepare(req)
        step = self.spec.chunk_bytes
        try:
            for i in range(0, len(data), step):
                await resp.write(data[i : i + step])
                await asyncio.sleep(self.spec.interval_ms / 1000)
            await resp.write_eof()
        except (ConnectionResetError, RuntimeError):
            finish(status, "client_disconnected")
            return resp
        finish(status, "injected")
        return resp
