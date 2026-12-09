#!/usr/bin/env bash
# Fetch and start the MCP conformance suite's reference server (everything-server)
# at a pinned commit. Usage: scripts/reference-server.sh [port]
set -euo pipefail
CONFORMANCE_SHA=96a6f9478b7f2e125cf0360a213383cf57533893
PORT="${1:-3002}"
DIR="$(cd "$(dirname "$0")/.." && pwd)/reference/conformance"

if [ ! -d "$DIR/.git" ]; then
  git init -q "$DIR"
  git -C "$DIR" remote add origin https://github.com/modelcontextprotocol/conformance.git
fi
git -C "$DIR" fetch -q --depth 1 origin "$CONFORMANCE_SHA"
git -C "$DIR" checkout -q FETCH_HEAD
SERVER="$DIR/examples/servers/typescript"
(cd "$SERVER" && npm ci --no-audit --no-fund --silent)

(cd "$SERVER" && PORT="$PORT" npx tsx everything-server.ts > "$DIR/../server.log" 2>&1 &)
for _ in $(seq 1 60); do
  if curl -s -o /dev/null "http://localhost:$PORT/mcp"; then
    echo "reference server up on http://localhost:$PORT/mcp"
    exit 0
  fi
  sleep 0.5
done
echo "reference server did not start; see reference/server.log" >&2
exit 1
