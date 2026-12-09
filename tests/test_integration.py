"""End-to-end checks against a real MCP server.

Needs MCPFAULT_UPSTREAM (e.g. http://localhost:3002, see scripts/reference-server.sh),
the Python driver extra and `npm ci` in drivers/typescript. Run with `pytest -m integration`.
"""

from __future__ import annotations

import asyncio
import os
import shutil
from pathlib import Path

import pytest

from mcpfault import config
from mcpfault.faults import FaultSpec
from mcpfault.matrix import run_one
from mcpfault.proxy import FaultProxy

pytestmark = pytest.mark.integration
UPSTREAM = os.environ.get("MCPFAULT_UPSTREAM", "")
ROOT = Path(__file__).resolve().parent.parent
requires_upstream = pytest.mark.skipif(not UPSTREAM, reason="MCPFAULT_UPSTREAM not set")


@requires_upstream
@pytest.mark.parametrize("client", ["python", "typescript"])
@pytest.mark.parametrize(("case_name", "outcome"), [("baseline", "ok"), ("rpc_error", "error")])
async def test_driver_sees_expected_outcome(client: str, case_name: str, outcome: str) -> None:
    m = config.load(ROOT / "matrix.toml")
    case = next(c for c in m.cases if c.name == case_name)
    cl = next(c for c in m.clients if c.name == client)
    t = next(t for t in m.timeouts if t.name == "5s")
    res = await run_one(UPSTREAM, m.tool, case, cl, t, 0, ROOT)
    assert res.record["outcome"] == outcome, res.record
    assert res.record["session_after"] == "alive"


@requires_upstream
@pytest.mark.skipif(shutil.which("npx") is None, reason="needs npx")
async def test_proxy_is_transparent_to_the_official_conformance_suite() -> None:
    proxy = FaultProxy(UPSTREAM, FaultSpec())
    await proxy.start()
    try:
        proc = await asyncio.create_subprocess_exec(
            "npx", "--yes", "@modelcontextprotocol/conformance@0.1.16", "server",
            "--url", f"{proxy.url}/mcp",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), 300)
    finally:
        await proxy.close()
    text = out.decode()
    summary = text[text.rfind("=== SUMMARY ==="):]
    assert proc.returncode == 0 and " 0 failed" in summary.splitlines()[-1], summary
