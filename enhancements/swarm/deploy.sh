#!/usr/bin/env bash
# Deploy the swarm scaffolding on a node.
#   ./deploy.sh hub  3     # node-1: full stack (redis+router+guardrail+soc) + 3 workers
#   ./deploy.sh edge 3     # node-2: relay+router+guardrail+soc + 3 workers, sharing node-1's bus
set -euo pipefail
cd "$(dirname "$0")"

PROFILE="${1:-hub}"      # hub | edge
WORKERS="${2:-3}"

if [ ! -f .env ]; then
  echo "ERROR: .env missing. Copy env.example to .env and fill the secrets." >&2
  exit 1
fi

echo "== building images =="
docker compose --profile "$PROFILE" build

echo "== starting stack (profile=$PROFILE, workers=$WORKERS) =="
docker compose --profile "$PROFILE" up -d --scale worker="$WORKERS"

echo "== seeding shared backlog (idempotent) =="
docker compose run --rm --no-deps worker python -m swarmkit.seed

echo "== status =="
docker compose --profile "$PROFILE" ps
