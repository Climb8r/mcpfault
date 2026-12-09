# mcpfault

[![ci](https://github.com/Climb8r/mcpfault/actions/workflows/ci.yml/badge.svg)](https://github.com/Climb8r/mcpfault/actions/workflows/ci.yml)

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
  C[official conformance suite] -. "40/40 through the proxy at fault=none (CI)" .-> P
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

## Relation to the official conformance suite

The [conformance suite](https://github.com/modelcontextprotocol/conformance) checks that implementations behave correctly when everything works. mcpfault checks what happens when the server or network misbehaves. The suite is also mcpfault's oracle: CI runs it through the proxy at zero fault and requires every check to pass. The first version failed `dns-rebinding-protection`, because rewriting the `Host` header hid forged hosts from the server. The proxy now forwards `Host` unchanged.

## Licence

MIT
