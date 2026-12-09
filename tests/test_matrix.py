from pathlib import Path

from mcpfault import config, stats
from mcpfault.matrix import classify, reinitialized
from mcpfault.spans import Span

ROOT = Path(__file__).resolve().parent.parent


def span(method: str | None, fault: str = "none") -> Span:
    return Span(0.0, "POST", method, 1, None, fault)


def test_classify() -> None:
    assert classify(None) == "crash"
    assert classify({"call": "ok"}) == "ok"
    assert classify({"call": "error", "is_timeout": True}) == "timeout"
    assert classify({"call": "error", "is_timeout": False}) == "error"
    assert classify({"call": "crash"}) == "crash"


def test_reinitialized_only_counts_after_the_fault() -> None:
    assert not reinitialized([span("initialize"), span("tools/call", "session_expired")])
    assert reinitialized([span("initialize"), span("tools/call", "session_expired"), span("initialize")])


def test_p95_nearest_rank() -> None:
    assert stats.p95([float(x) for x in range(1, 21)]) == 19.0
    assert stats.p95([3.0]) == 3.0


def test_summarize_groups_cells() -> None:
    recs = [
        {"case": "c", "client": "py", "timeout": "t", "outcome": o, "passed": o == "ok",
         "call_s": s, "reinitialized": False, "session_after": "alive"}
        for o, s in [("ok", 1.0), ("ok", 2.0), ("error", 3.0), ("ok", 4.0)]
    ]
    (row,) = stats.summarize(recs)
    assert row["n"] == 4 and row["pass_rate"] == 0.75 and row["median_s"] == 2.5
    assert row["outcomes"] == "error:1 ok:3"


def test_shipped_matrix_loads() -> None:
    m = config.load(ROOT / "matrix.toml")
    assert {c.name for c in m.clients} == {"python", "typescript"}
    assert len(m.cases) >= 14
    assert all(c.expect for c in m.cases)
