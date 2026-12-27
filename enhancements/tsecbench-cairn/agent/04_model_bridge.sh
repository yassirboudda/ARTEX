#!/usr/bin/env bash
# Model bridge: LiteLLM proxy that accepts Anthropic /v1/messages (what the claudecode
# worker speaks) and forwards to Nebius Token Factory (OpenAI-compatible) for dev.
# Dev only — Token Factory is NOT whitelisted for ranked runs.
set -euo pipefail
TSEC_HOME="${TSEC_HOME:-$HOME/tsec}"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
BRIDGE_DIR="$TSEC_HOME/bridge"
mkdir -p "$BRIDGE_DIR"

if [ ! -x "$BRIDGE_DIR/.venv/bin/litellm" ]; then
  echo "=== installing litellm (dedicated venv) ==="
  uv venv "$BRIDGE_DIR/.venv"
  uv pip install --python "$BRIDGE_DIR/.venv/bin/python" 'litellm[proxy]'
fi

cat > "$BRIDGE_DIR/config.yaml" <<'YAML'
model_list:
  - model_name: ds-flash-dev
    litellm_params:
      model: openai/deepseek-ai/DeepSeek-V4.1-Flash-1017-fast
      api_base: https://api.tokenfactory.nebius.com/v1
      api_key: os.environ/TF_KEY
litellm_settings:
  drop_params: true
YAML

if ! curl -s -m 3 http://127.0.0.1:4000/health/liveliness >/dev/null 2>&1; then
  echo "=== starting litellm proxy on :4000 ==="
  pkill -f "litellm.*config.yaml" 2>/dev/null || true
  TF_KEY="$(cat "$TSEC_HOME/tf_key")" nohup "$BRIDGE_DIR/.venv/bin/litellm" \
    --config "$BRIDGE_DIR/config.yaml" --port 4000 >"$BRIDGE_DIR/litellm.log" 2>&1 &
  for i in $(seq 1 40); do curl -s -m 3 http://127.0.0.1:4000/health/liveliness >/dev/null 2>&1 && break; sleep 2; done
fi

echo "--- proxy health ---"; curl -s -m 5 http://127.0.0.1:4000/health/liveliness; echo
echo "--- Anthropic /v1/messages ping -> Token Factory ---"
curl -s -m 90 http://127.0.0.1:4000/v1/messages \
  -H 'content-type: application/json' -H 'x-api-key: sk-dev' -H 'anthropic-version: 2023-06-01' \
  -d '{"model":"ds-flash-dev","max_tokens":32,"messages":[{"role":"user","content":"reply with exactly one word: pong"}]}' \
  | head -c 800; echo
echo "BRIDGE_DONE"
