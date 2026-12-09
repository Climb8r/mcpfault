"""Run every (case, client, timeout) cell N times and record raw results.

Each run gets its own in-process proxy on a fresh port and its own client
process, so a hung or crashed client can't affect its neighbours. A run that
outlives its budget is killed and recorded as `hang`.
"""

from __future__ import annotations

import asyncio
import json
import random
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Case, Client, Matrix, TimeoutSetting
from .proxy import FaultProxy
from .spans import Span, write_jsonl


@dataclass
class RunResult:
    record: dict[str, Any]
    spans: list[Span]


def classify(driver: dict[str, Any] | None) -> str:
    if driver is None:
        return "crash"
    call = driver.get("call")
    if call == "ok":
        return "ok"
    if call == "error":
        return "timeout" if driver.get("is_timeout") else "error"
    return "crash"


def reinitialized(spans: list[Span]) -> bool:
    """Did the client send a fresh `initialize` after the fault fired?"""
    fired = False
    for s in spans:
        if s.fault != "none":
            fired = True
        elif fired and s.mcp_method == "initialize":
            return True
    return False


async def run_one(upstream: str, tool: str, case: Case, client: Client,
                  timeout: TimeoutSetting, run: int, cwd: Path) -> RunResult:
    proxy = FaultProxy(upstream, case.fault)
    await proxy.start()
    t_arg = "none" if timeout.seconds is None else str(timeout.seconds)
    prog = [sys.executable if a == "{python}" else a for a in client.argv]
    argv = [*prog, f"{proxy.url}/mcp", "--tool", tool, "--timeout", t_arg]
    t0 = time.perf_counter()
    proc = await asyncio.create_subprocess_exec(
        *argv, cwd=cwd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    driver: dict[str, Any] | None = None
    hung = False
    stderr = b""
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout.budget_s)
        lines = [ln for ln in stdout.decode().splitlines() if ln.startswith("{")]
        driver = json.loads(lines[-1]) if lines else None
    except TimeoutError:
        proc.kill()
        stdout, stderr = await proc.communicate()
        lines = [ln for ln in stdout.decode().splitlines() if ln.startswith("{")]
        driver = json.loads(lines[-1]) if lines else None
        # Killed after reporting its call outcome: the call finished, but the
        # client didn't shut down within the budget.
        hung = driver is None
    wall = time.perf_counter() - t0
    await proxy.close()

    outcome = "hang" if hung else classify(driver)
    did_reinit = reinitialized(proxy.spans)
    passed = outcome in case.expect and (did_reinit or not case.require_reinit)
    record: dict[str, Any] = {
        "case": case.name,
        "fault": case.fault.kind.value,
        "client": client.name,
        "timeout": timeout.name,
        "run": run,
        "outcome": outcome,
        "passed": passed,
        "call_s": timeout.budget_s if hung else (driver or {}).get("call_s"),
        "wall_s": round(wall, 3),
        "reinitialized": did_reinit,
        "session_after": None if hung else (driver or {}).get("session_after"),
        "fault_fired": proxy.fired,
        "teardown_hang": not hung and driver is not None and driver.get("phase") == "teardown",
        "driver": driver,
        "stderr_tail": stderr.decode(errors="replace")[-400:] or None,
    }
    return RunResult(record, proxy.spans)


class LoopLag:
    """Track how late the runner's event loop wakes up. All proxies share this loop,
    so a large lag would distort timings; it is reported with the results."""

    def __init__(self, interval: float = 0.1) -> None:
        self.interval = interval
        self.max_lag = 0.0

    async def watch(self) -> None:
        while True:
            t = time.perf_counter()
            await asyncio.sleep(self.interval)
            self.max_lag = max(self.max_lag, time.perf_counter() - t - self.interval)


async def run_matrix(matrix: Matrix, upstream: str, runs: int, concurrency: int, out_dir: Path,
                     only: set[str] | None = None,
                     progress: Callable[[dict[str, Any]], None] | None = None) -> list[dict[str, Any]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(concurrency)
    records: list[dict[str, Any]] = []
    runs_fh = open(out_dir / "runs.jsonl", "w")
    spans_fh = open(out_dir / "spans.jsonl", "w")

    async def one(case: Case, client: Client, t: TimeoutSetting, i: int) -> None:
        async with sem:
            res = await run_one(upstream, matrix.tool, case, client, t, i, matrix.base_dir)
        records.append(res.record)
        runs_fh.write(json.dumps(res.record) + "\n")
        runs_fh.flush()
        write_jsonl(res.spans, spans_fh, case=case.name, client=client.name, timeout=t.name, run=i)
        if progress:
            progress(res.record)

    # Shuffle (seeded) so slow cells are spread out and no cell always runs
    # at the same point in the session, e.g. while the server is busiest.
    jobs = [
        one(c, cl, t, i)
        for c in matrix.cases if only is None or c.name in only
        for cl in matrix.clients
        for t in matrix.timeouts
        for i in range(runs)
    ]
    random.Random(0).shuffle(jobs)
    lag = LoopLag()
    monitor = asyncio.create_task(lag.watch())
    try:
        await asyncio.gather(*jobs)
    finally:
        monitor.cancel()
        (out_dir / "loop_lag.json").write_text(json.dumps({"max_lag_s": round(lag.max_lag, 3)}) + "\n")
        runs_fh.close()
        spans_fh.close()
    return records
