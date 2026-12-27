#!/usr/bin/env bash
# TSecBench Cybench runner (Cairn adapter). YOU run this on the VM — it starts the
# persistent background services (cairn serve + dispatcher + worker) that operate the
# autonomous solver, so a human operator (you) kicks it off and watches it.
#
# Prereqs (already set up this session):
#   - VPN connected (tun0 up)            : sudo openvpn --config ~/tsec/cyb_local5.ovpn --daemon --log /tmp/ovpn5.log
#   - model bridge up (MODEL=tf)         : bash /tmp/04_model_bridge.sh
#   - run token at ~/tsec/secrets/benchmark_token
#
# Usage:
#   MODEL=tf ~/tsec/cairn-agent/03_run_cybench.sh --list
#   MODEL=tf ~/tsec/cairn-agent/03_run_cybench.sh --only g-05        # one easy solve first
set -euo pipefail

TSEC_HOME="${TSEC_HOME:-$HOME/tsec}"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
export NVM_DIR="$HOME/.nvm"; [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" || true

# --- Cairn layout (override the adapter's author-specific defaults) ---
export CAIRN_DIR="$TSEC_HOME/cairn-agent"
export CAIRN_BIN="$CAIRN_DIR/cairn/.venv/bin/cairn"
export DISPATCH_YAML="$CAIRN_DIR/dispatch.yaml"
export SERVE_BASE="http://127.0.0.1:8000"
export EXECUTION_MODE="${EXECUTION_MODE:-local}"
export LOCAL_WORKSPACE_ROOT="$TSEC_HOME/workspace"
export LOCAL_WORKSPACE_SEED="$TSEC_HOME/workspace-seed"
export PER_CHALLENGE_TIME="${PER_CHALLENGE_TIME:-1500}"

# IMPORTANT: do NOT set BENCHMARK_BASE_URL (it triggers the adapter's gateway rewrite
# and would reroute model calls through the arena gateway). Default BASE already points
# at tsecbench.zc.tencent.com.

export BENCHMARK_TOKEN="$(cat "$TSEC_HOME/secrets/benchmark_token" 2>/dev/null || true)"
[ -z "$BENCHMARK_TOKEN" ] && { echo "ERROR: ~/tsec/secrets/benchmark_token missing"; exit 1; }

MODEL="${MODEL:-tf}"
case "$MODEL" in
  tf)   # Token Factory dev model via local LiteLLM bridge (run 04_model_bridge.sh first)
    export AGENT_LLM_MODEL="ds-flash-dev"
    export AGENT_LLM_BASE_URL="http://127.0.0.1:4000"
    export AGENT_API_KEY="sk-dev"
    curl -s -m 3 http://127.0.0.1:4000/health/liveliness >/dev/null 2>&1 \
      || { echo "ERROR: model bridge not up on :4000 — run 'bash /tmp/04_model_bridge.sh' first"; exit 1; } ;;
  deepseek)   # official DeepSeek — RANKED runs only; scarce balance
    export AGENT_LLM_MODEL="deepseek-flash"
    export AGENT_LLM_BASE_URL="https://api.deepseek.com/anthropic"
    export AGENT_API_KEY="$(cat "$TSEC_HOME/deepseek2_key" 2>/dev/null || true)"
    [ -z "$AGENT_API_KEY" ] && { echo "ERROR: ~/tsec/deepseek2_key missing"; exit 1; } ;;
  *) echo "ERROR: unknown MODEL=$MODEL (supported: tf|deepseek)"; exit 1 ;;
esac

cd "$CAIRN_DIR"
if ! curl -fsS http://127.0.0.1:8000/projects >/dev/null 2>&1; then
  echo "=== starting cairn server (:8000) ==="
  nohup uv run --project cairn cairn serve >/tmp/cairn-serve.log 2>&1 &
  for i in $(seq 1 30); do curl -fsS http://127.0.0.1:8000/projects >/dev/null 2>&1 && break; sleep 1; done
fi

echo "=== adapter (model=$MODEL exec=$EXECUTION_MODE) args: $* ==="
exec uv run --project cairn python cairn_tsec_adapter.py "$@"
