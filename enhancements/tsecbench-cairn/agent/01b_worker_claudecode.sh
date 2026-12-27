#!/usr/bin/env bash
# Installs the claudecode worker backend deps (Node + claude CLI), userspace, no sudo.
# Only needed if you use the `claudecode` worker with DeepSeek (the leaderboard default).
# The claude CLI is driven by deepseek-flash via ANTHROPIC_* env vars set by the runner.
set -euo pipefail

echo "=== nvm + node (userspace) ==="
if [ ! -d "$HOME/.nvm" ]; then
  curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
fi
export NVM_DIR="$HOME/.nvm"
# shellcheck disable=SC1091
. "$NVM_DIR/nvm.sh"
nvm install --lts
node --version

echo "=== claude CLI (global, into nvm prefix — no sudo) ==="
npm install -g @anthropic-ai/claude-code
claude --version || echo "WARN: claude --version failed"
echo "WORKER_CLAUDECODE_DONE"
