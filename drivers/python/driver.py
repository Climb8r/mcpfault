"""Client driver for the official MCP Python SDK.

Usage: driver.py URL [--tool NAME] [--timeout SECONDS|none]
Connects, calls one tool, then checks the session with tools/list.
Prints one JSON object on stdout.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from importlib.metadata import version
from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

REQUEST_TIMEOUT = -32001


def describe(exc: BaseException) -> dict[str, Any]:
    while isinstance(exc, BaseExceptionGroup) and len(exc.exceptions) == 1:
        exc = exc.exceptions[0]
    code = getattr(exc, "code", None)
    return {
        "error_type": type(exc).__name__,
        "error_code": code if isinstance(code, int) else None,
        "error_message": str(exc)[:200],
        "is_timeout": code == REQUEST_TIMEOUT,
    }


async def run(url: str, tool: str, timeout: float | None, out: dict[str, Any]) -> None:
    out["phase"] = "connect"
    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1], read_timeout_seconds=timeout) as s:
            await s.initialize()
            out["phase"] = "call"
            t = out["_t"] = time.perf_counter()
            try:
                r = await s.call_tool(tool, {})
                out["call"] = "error" if getattr(r, "is_error", False) else "ok"
                content = getattr(r, "content", []) or []
                out["result_chars"] = sum(len(getattr(c, "text", "") or "") for c in content)
            except Exception as e:  # noqa: BLE001 - classifying is the point
                out["call"] = "error"
                out.update(describe(e))
            out["call_s"] = round(time.perf_counter() - t, 3)
            out["phase"] = "session_check"
            try:
                await asyncio.wait_for(s.list_tools(), 5)
                out["session_after"] = "alive"
            except Exception as e:  # noqa: BLE001
                out["session_after"] = "dead"
                out["session_error"] = describe(e)["error_message"]
            # Report before teardown, so a client that hangs on close still
            # gets its call outcome recorded.
            out["phase"] = "teardown"
            print(json.dumps({k: v for k, v in out.items() if k != "_t"}), flush=True)
    out["phase"] = "done"


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--tool", default="test_simple_text")
    p.add_argument("--timeout", default="none")
    a = p.parse_args()
    timeout = None if a.timeout == "none" else float(a.timeout)
    out: dict[str, Any] = {"sdk": "python", "sdk_version": version("mcp")}
    try:
        asyncio.run(run(a.url, a.tool, timeout, out))
    except BaseException as e:  # noqa: BLE001
        # The session itself blew up (not just the call): record where and when.
        if "_t" in out and "call_s" not in out:
            out["call_s"] = round(time.perf_counter() - out["_t"], 3)
        out.update({"call": out.get("call", "crash") if out["phase"] != "call" else "crash",
                    "crashed_in": out["phase"], **describe(e)})
    out.pop("_t", None)
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
