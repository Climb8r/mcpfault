#!/usr/bin/env bash
# Reproduce results/ from scratch: drivers, reference server, full matrix.
# RUNS (default 20) and CONCURRENCY (default 8) can be overridden.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${PORT:-3002}"

python3 -m venv .venv
.venv/bin/pip install -q -e ".[drivers]"
(cd drivers/typescript && npm ci --no-audit --no-fund --silent)

scripts/reference-server.sh "$PORT"
trap 'pkill -f "everything-server.ts" || true' EXIT

.venv/bin/mcpfault run --upstream "http://localhost:$PORT" \
  --runs "${RUNS:-20}" --concurrency "${CONCURRENCY:-8}" --out results
