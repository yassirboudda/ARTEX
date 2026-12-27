#!/usr/bin/env bash
# Cost-free plumbing check: proves the Cairn engine installs & runs on the VM.
# No model, no money, no TSecBench token. Uses the built-in mock worker.
set -euo pipefail
TSEC_HOME="${TSEC_HOME:-$HOME/tsec}"
CAIRN_DIR="$TSEC_HOME/cairn-agent"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
cd "$CAIRN_DIR"

echo "=== starting cairn server (port 8000) ==="
uv run --project cairn cairn serve >/tmp/cairn-serve.log 2>&1 &
SERVE_PID=$!
trap 'kill $SERVE_PID 2>/dev/null || true' EXIT

# wait for health
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/projects >/dev/null 2>&1; then echo "server up"; break; fi
  sleep 1
done

echo "=== dispatcher startup health-check only (mock worker, no run) ==="
uv run --project cairn cairn dispatch --config dispatch_mock.yaml --startup-healthcheck-only 2>&1 | tail -20

echo "ENGINE_CHECK_DONE"
