#!/usr/bin/env bash
# Bootstrap the Cairn benchmark-agent engine on the TSecBench dev VM.
# Model-agnostic: installs the Cairn kernel + adapter deps only. No secrets, no
# model CLI, no money. Idempotent — safe to re-run.
set -euo pipefail

TSEC_HOME="${TSEC_HOME:-$HOME/tsec}"
REPO_URL="https://github.com/jingkeyimeng/cairn-agent.git"
mkdir -p "$TSEC_HOME"
cd "$TSEC_HOME"

echo "=== [1/5] uv (userspace, no sudo) ==="
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
uv --version

echo "=== [2/5] clone cairn-agent ==="
if [ ! -d cairn-agent/.git ]; then
  git clone --depth 1 "$REPO_URL"
fi
cd cairn-agent

echo "=== [3/5] uv sync (Cairn kernel deps) ==="
uv sync --project cairn

echo "=== [4/5] ensure adapter runtime deps (requests/urllib3) ==="
if ! uv run --project cairn python -c "import requests, urllib3" 2>/dev/null; then
  uv add --project cairn requests urllib3
fi
uv run --project cairn python -c "import requests, urllib3; print('adapter deps ok')"

echo "=== [5/5] workspace dirs ==="
mkdir -p "$TSEC_HOME/workspace" "$TSEC_HOME/workspace-seed" "$TSEC_HOME/cairn-agent/tsec_runs"

echo "--- cairn entrypoint check ---"
uv run --project cairn cairn --help 2>&1 | head -8 || echo "WARN: cairn --help failed"
echo "CAIRN_BOOTSTRAP_DONE  (dir=$TSEC_HOME/cairn-agent)"
