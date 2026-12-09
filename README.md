# mcpfault

[![CI](https://github.com/Climb8r/mcpfault/actions/workflows/ci.yml/badge.svg)](https://github.com/Climb8r/mcpfault/actions/workflows/ci.yml)

Fault injection for the [Model Context Protocol](https://modelcontextprotocol.io). mcpfault is a reverse proxy for MCP's Streamable HTTP transport that understands JSON-RPC and SSE. It can stall one `tools/call`, cut an SSE stream in half, rewrite a response id, or expire a session, and then record what the client did. A matrix runner repeats each fault against the official Python and TypeScript SDKs and reports how often each one recovers, fails cleanly, or hangs.

```mermaid
flowchart LR
  R[matrix runner] -- spawns per run --> D[client driver<br/>Python SDK / TS SDK]
  R -- starts per run --> P[FaultProxy<br/>fresh port, one fault]
  D -- Streamable HTTP --> P
  P -- forwards or breaks --> S[MCP server]
  P -- spans --> J[(spans.jsonl)]
  D -- one JSON line --> R
  R --> O[(runs.jsonl → summary.csv / summary.md)]
  C[official conformance suite] -. "40/40 through the proxy at fault=none" .-> P
```

## Quickstart

```bash
pip install -e ".[drivers]"                 # proxy + Python SDK driver (mcp==2.3.0)
(cd drivers/typescript && npm ci)           # TS SDK driver (@modelcontextprotocol/sdk 1.32.2)
scripts/reference-server.sh 3002            # conformance reference server, pinned commit

# one proxy, by hand
mcpfault proxy --upstream http://localhost:3002 --port 4000 --fault hang
python drivers/python/driver.py http://127.0.0.1:4000/mcp

# the full matrix (14 cases x 2 SDKs x 2 timeout settings x 20 runs)
mcpfault run --upstream http://localhost:3002 --runs 20 --out results
```

`scripts/reproduce.sh` does all of this from a clean checkout.

Fault cases live in [`matrix.toml`](matrix.toml). Each case names the outcomes a robust client may show (`ok`, `error`, `timeout`); `hang` (still waiting when the harness budget runs out) and `crash` (the whole client session died) never pass.

## Findings

Full matrix: 14 cases × 2 SDKs × 2 timeout settings × 20 runs = 1,120 runs, 9 Dec 2026. Server: the conformance suite's reference `everything-server` at commit 96a6f94. Clients: Python `mcp` 2.3.0 and TypeScript `@modelcontextprotocol/sdk` 1.32.2. Raw data and the full table (all 56 cells, with median and p95) are in [`results/`](results/SUMMARY.md).

Default client timeout settings, n=20 per cell:

| Fault on `tools/call` | Python `mcp` 2.3.0 | TypeScript SDK 1.32.2 |
|---|---|---|
| none (baseline) | ok 20/20 | ok 20/20 |
| stalled, never answered | **still waiting at 75 s budget, 20/20** | timeout at 60 s, 20/20 |
| connection closed before response | **whole session dies (`RemoteProtocolError`), 20/20** | one call fails, session usable, 20/20 |
| response with wrong JSON-RPC id | **accepted as the answer, 20/20** | times out at 60 s, 18/20 |
| malformed / invalid JSON-RPC response | error in ~10 ms, 20/20 each | waits for 60 s timeout, 16–18/20 |
| 2 MiB tool result | error: SSE event over the 1 MiB limit, 20/20 | ok 20/20 |
| HTTP 404 for the session | error, **no re-initialise, 0/20** | error, **no re-initialise, 0/20** |
| truncated SSE stream (resumption) | recovered 15/20 | recovered 15/20 |

The last row turned out to be the reference server's fault. Its SSE event ids are `<stream>::<milliseconds>_<uuid>`, and `replayEventsAfter` compares them as strings, so when the priming event and the response are stored in the same millisecond (407/500 calls in a direct probe), the response can sort first and is never replayed (206/500). After a small local patch that makes event ids increase in store order, both SDKs recovered 20/20.

The spec says a client that gets HTTP 404 for a request carrying `Mcp-Session-Id` **MUST** start a new session (2025-11-25, transports). Neither SDK did.

With a 5 s client timeout, the truncated-stream case timed out 20/20 on both SDKs. The server's `retry: 5000` makes clients wait 5 s before resuming, so recovery never beats the timeout.

## Limitations

- Streamable HTTP only; no stdio yet. One server (the conformance reference server), loopback only.
- "hang" means still waiting when the harness budget ran out (75 s on default settings, 20 s on the 5 s setting), not proven infinite.
- In some TS cells (1–4 of 20 runs in `malformed_json`, `invalid_jsonrpc`, `wrong_id`, `truncate`), the driver process was still alive at the 75 s budget, even though the SDK's request timeout is 60 s and the call usually did time out. The same shows up 1–2 times for Python `slow_drip`. This is unexplained. One possibility is that the client hangs while shutting down after reporting its result. The harness now records the driver's result before teardown, but that re-run isn't part of these results.
- n=20 per cell, so rates of 5–10% are a handful of runs.
- `oversized` is a difference in defaults (Python's 1 MiB SSE event limit), not necessarily a bug.

## Relation to the official conformance suite

The [conformance suite](https://github.com/modelcontextprotocol/conformance) checks that implementations behave correctly when everything works. mcpfault checks what happens when the server or network misbehaves. The suite is also mcpfault's oracle: the integration tests (`pytest -m integration`) run it through the proxy at zero fault and require every check to pass. The first version failed `dns-rebinding-protection`, because rewriting the `Host` header hid forged hosts from the server. The proxy now forwards `Host` unchanged.

## Licence

MIT
