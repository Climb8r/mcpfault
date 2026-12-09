"""Summary statistics over raw run records."""

from __future__ import annotations

import csv
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

KEY = ("case", "client", "timeout")


def p95(xs: list[float]) -> float:
    """Nearest-rank 95th percentile."""
    s = sorted(xs)
    return s[max(0, math.ceil(0.95 * len(s)) - 1)]


def summarize(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[tuple(r[k] for k in KEY)].append(r)
    rows = []
    for key, rs in groups.items():
        times = [float(r["call_s"]) for r in rs if r["call_s"] is not None]
        outcomes = Counter(r["outcome"] for r in rs)
        rows.append({
            **dict(zip(KEY, key, strict=True)),
            "n": len(rs),
            "pass_rate": round(sum(r["passed"] for r in rs) / len(rs), 3),
            "outcomes": " ".join(f"{k}:{v}" for k, v in sorted(outcomes.items())),
            "median_s": round(statistics.median(times), 3) if times else None,
            "p95_s": round(p95(times), 3) if times else None,
            "reinit_rate": round(sum(r["reinitialized"] for r in rs) / len(rs), 3),
            "session_alive_rate": round(
                sum(r.get("session_after") == "alive" for r in rs) / len(rs), 3),
        })
    rows.sort(key=lambda r: (r["case"], r["client"], r["timeout"]))
    return rows


def write(rows: list[dict[str, Any]], out_dir: Path) -> None:
    if not rows:
        return
    with open(out_dir / "summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cols = list(rows[0])
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n")
