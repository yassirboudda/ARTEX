#!/usr/bin/env bash
# Open the bank's published port to the swarm nodes ONLY, at the Docker layer.
# A published container port is delivered through the DOCKER-USER chain (ip filter),
# NOT the host INPUT chain, so the host's default-deny does not cover it. harden.sh's
# DOCKER-USER drops all new inbound on the primary iface; here we insert allows for
# the swarm nodes + our admin IP to the bank port, BEFORE that drop.
#   usage: sudo bash bank-firewall.sh <bank_port> <admin_ip>
set -euo pipefail
PORT="${1:-8000}"
ADMIN_IP="${2:-185.13.107.125}"
PRIMARY_IF="$(ip route get 1.1.1.1 2>/dev/null | awk '{print $5; exit}')"

if ! nft list chain ip filter DOCKER-USER >/dev/null 2>&1; then
  echo "DOCKER-USER chain not present (is the bank container running?)" >&2
  exit 1
fi

# remove any stale allows we added before (idempotent-ish: flush + rebuild base)
nft flush chain ip filter DOCKER-USER
nft add rule ip filter DOCKER-USER ip daddr 169.254.169.254 drop
nft add rule ip filter DOCKER-USER ip saddr { 10.48.0.54, 10.48.0.55 } tcp dport "$PORT" accept
nft add rule ip filter DOCKER-USER ip saddr "$ADMIN_IP" tcp dport "$PORT" accept
nft add rule ip filter DOCKER-USER iifname "${PRIMARY_IF:-eth0}" ct state new drop
nft add rule ip filter DOCKER-USER return

echo "PROOF: DOCKER-USER now ="
nft list chain ip filter DOCKER-USER
