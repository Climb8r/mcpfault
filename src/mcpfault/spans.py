"""Span records for each proxied exchange.

Attribute names follow the OpenTelemetry MCP semantic conventions
(`mcp.method.name`, `mcp.session.id`) where one exists.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import IO, Any


@dataclass
class Span:
    start: float
    http_method: str
    mcp_method: str | None
    request_id: Any
    session_id: str | None
    fault: str
    status: int | None = None
    duration_ms: float | None = None
    error_type: str | None = None

    def to_otel_attrs(self) -> dict[str, Any]:
        return {
            "http.request.method": self.http_method,
            "mcp.method.name": self.mcp_method,
            "jsonrpc.request.id": self.request_id,
            "mcp.session.id": self.session_id,
            "http.response.status_code": self.status,
            "error.type": self.error_type,
            "mcpfault.fault": self.fault,
        }


def write_jsonl(spans: list[Span], fh: IO[str], **extra: Any) -> None:
    for s in spans:
        fh.write(json.dumps({**extra, **asdict(s)}) + "\n")
