"""Command-line entry point: `mcpfault proxy`, `mcpfault run`, `mcpfault summarize`."""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from . import __version__, config, stats
from .faults import FaultKind, FaultSpec
from .matrix import run_matrix
from .proxy import FaultProxy


async def _serve(upstream: str, spec: FaultSpec, port: int) -> None:
    proxy = FaultProxy(upstream, spec)
    await proxy.start(port)
    print(f"mcpfault {spec.kind.value} proxy on {proxy.url} -> {upstream}", file=sys.stderr)
    try:
        await asyncio.Event().wait()
    finally:
        await proxy.close()


def _write_environment(out: Path, records: list[dict[str, object]], a: argparse.Namespace,
                       started: str) -> None:
    sdks = sorted({f"{d['sdk']} {d.get('sdk_version')}" for r in records
                   if isinstance(d := r.get("driver"), dict) and d.get("sdk_version")})
    try:
        node = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()
    except OSError:
        node = None
    env = {
        "mcpfault": __version__, "started_utc": started,
        "finished_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "runs_per_cell": a.runs, "concurrency": a.concurrency, "upstream": a.upstream,
        "client_sdks": sdks, "python": platform.python_version(), "node": node,
        "platform": platform.platform(),
    }
    (out / "environment.json").write_text(json.dumps(env, indent=2) + "\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mcpfault", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    px = sub.add_parser("proxy", help="run a single fault proxy")
    px.add_argument("--upstream", required=True, help="e.g. http://localhost:3000")
    px.add_argument("--port", type=int, default=4000)
    px.add_argument("--fault", choices=[k.value for k in FaultKind], default="none")
    px.add_argument("--method", default="tools/call", help="JSON-RPC method to target ('*' = any)")
    px.add_argument("--times", type=int, default=0, help="how many matching requests to break (0 = all)")
    px.add_argument("--delay-ms", type=int, default=2000)

    rn = sub.add_parser("run", help="run a fault matrix")
    rn.add_argument("--upstream", required=True)
    rn.add_argument("--matrix", default="matrix.toml")
    rn.add_argument("--runs", type=int, default=20)
    rn.add_argument("--concurrency", type=int, default=6)
    rn.add_argument("--out", default="results")
    rn.add_argument("--only", nargs="*", help="case names to run")

    sm = sub.add_parser("summarize", help="recompute summary from results/runs.jsonl")
    sm.add_argument("--out", default="results")

    a = p.parse_args(argv)
    if a.cmd == "proxy":
        spec = FaultSpec(kind=FaultKind(a.fault), method=None if a.method == "*" else a.method,
                         times=a.times or None, delay_ms=a.delay_ms)
        try:
            asyncio.run(_serve(a.upstream, spec, a.port))
        except KeyboardInterrupt:
            pass
        return 0

    out = Path(a.out)
    if a.cmd == "run":
        m = config.load(a.matrix)

        def progress(r: dict[str, object]) -> None:
            mark = "pass" if r["passed"] else "FAIL"
            print(f"{r['case']:<16} {r['client']:<11} {r['timeout']:<12} #{r['run']:<3} "
                  f"{r['outcome']:<8} {r['call_s']}s {mark}", flush=True)

        started = datetime.now(UTC).isoformat(timespec="seconds")
        records = asyncio.run(run_matrix(m, a.upstream, a.runs, a.concurrency, out,
                                         set(a.only) if a.only else None, progress))
        _write_environment(out, records, a, started)
    else:
        records = [json.loads(ln) for ln in open(out / "runs.jsonl")]
    rows = stats.summarize(records)
    stats.write(rows, out)
    print((out / "summary.md").read_text() if rows else "no runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
