"""Minimal Server-Sent Events parsing and serialisation.

Only what the proxy needs: split a buffered body into events, find the
JSON-RPC message inside each one, and write the events back out.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Event:
    """One SSE event, kept as ordered (field, value) pairs so it round-trips."""

    fields: list[tuple[str, str]] = field(default_factory=list)

    @property
    def data(self) -> str:
        return "\n".join(v for k, v in self.fields if k == "data")

    def set_data(self, data: str) -> None:
        rest = [(k, v) for k, v in self.fields if k != "data"]
        self.fields = rest + [("data", line) for line in data.split("\n")]

    def message(self) -> dict[str, Any] | None:
        """The JSON-RPC object in this event's data, if there is one."""
        try:
            obj = json.loads(self.data)
        except ValueError:
            return None
        return obj if isinstance(obj, dict) else None

    def encode(self) -> bytes:
        lines = [f"{k}: {v}" if k else f": {v}" for k, v in self.fields]
        return ("\n".join(lines) + "\n\n").encode()


def parse(body: bytes) -> list[Event]:
    text = body.decode("utf-8", errors="replace").replace("\r\n", "\n")
    events: list[Event] = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        ev = Event()
        for line in block.split("\n"):
            name, sep, value = line.partition(":")
            if not sep:
                ev.fields.append((name, ""))
                continue
            ev.fields.append((name, value[1:] if value.startswith(" ") else value))
        events.append(ev)
    return events


def encode(events: list[Event]) -> bytes:
    return b"".join(ev.encode() for ev in events)


def is_response(msg: dict[str, Any] | None) -> bool:
    return msg is not None and "id" in msg and ("result" in msg or "error" in msg)
