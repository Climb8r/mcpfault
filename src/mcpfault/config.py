"""Load a matrix file (TOML): fault cases, client drivers and timeout settings."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .faults import FaultSpec

OUTCOMES = {"ok", "error", "timeout", "hang", "crash"}


@dataclass(frozen=True)
class Case:
    name: str
    fault: FaultSpec
    expect: frozenset[str]
    require_reinit: bool = False
    note: str = ""


@dataclass(frozen=True)
class Client:
    name: str
    argv: tuple[str, ...]


@dataclass(frozen=True)
class TimeoutSetting:
    name: str
    seconds: float | None
    budget_s: float


@dataclass(frozen=True)
class Matrix:
    tool: str
    cases: list[Case]
    clients: list[Client]
    timeouts: list[TimeoutSetting]
    base_dir: Path = field(default=Path("."))


def _case(d: dict[str, Any]) -> Case:
    d = dict(d)
    expect = frozenset(d.pop("expect"))
    unknown = expect - OUTCOMES
    if unknown:
        raise ValueError(f"case {d.get('name')}: unknown outcomes {sorted(unknown)}")
    name = d.pop("name")
    reinit = bool(d.pop("require_reinit", False))
    note = str(d.pop("note", ""))
    return Case(name, FaultSpec.from_dict(d), expect, reinit, note)


def load(path: str | Path) -> Matrix:
    path = Path(path)
    raw = tomllib.loads(path.read_text())
    return Matrix(
        tool=raw.get("tool", "test_simple_text"),
        cases=[_case(c) for c in raw["case"]],
        clients=[Client(c["name"], tuple(c["argv"])) for c in raw["client"]],
        timeouts=[
            TimeoutSetting(t["name"], t.get("seconds"), float(t["budget_s"])) for t in raw["timeout"]
        ],
        base_dir=path.parent,
    )
