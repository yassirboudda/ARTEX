# ARTEX / CAIRN swarm scaffolding

Orchestration + security plumbing for the agent swarm. **Inference is mocked
tonight** (no GPU) — this proves the collaboration, routing, isolation and
guardrail machinery. The abliterated self-hosted models attach tomorrow on GPUs.

## Shape

```
          ┌──────────────── node-1 (hub, 10.48.0.55) ────────────────┐
          │  redis (shared bus + dedup, pw + VPC-firewalled)          │
          │  router   guardrail──┐   soc                              │
          │  worker × N (internal-only net, no direct internet)       │
          └───────────────────────┼──────────────────────────────────┘
                                   │ egress via rotating Decodo proxies
          ┌──────────────── node-2 (edge, 10.48.0.54) ───────────────┐
          │  redisrelay → hub redis    router   guardrail   soc       │
          │  worker × N  (share the SAME bus, SAME dedup set)         │
          └──────────────────────────────────────────────────────────┘
```

* **Shared bus / dedup** — one Redis. `claim()` is an atomic swarm-wide lock, so a
  task is executed by exactly one agent across *both* nodes. `tested` is a shared
  knowledge set: once anything is checked, every agent everywhere skips it.
* **Model router** — `worker` tier → self-hosted models (mock tonight); `reviewer`
  tier → scarce metered APIs (DeepSeek V4.1 Pro / Kimi K3.1 Pro) behind a hard
  concurrency=1 + USD budget cap, callable only by the single reviewer agent.
* **Egress guardrail** — the ONLY way out. Enforces arena scope + no-fuzz/no-DoS
  server-side, and forwards allowed traffic through rotating Decodo proxies with a
  rotated UA. Workers have no direct internet (internal Docker network).
* **SOC** — blue team; tails the audit stream, flags a worker that keeps tripping
  the guardrail as a possible zombie to kill + respawn.
* **Nemo Claw isolation** — every container: `cap_drop ALL`, `no-new-privileges`,
  read-only rootfs, pids/mem/cpu limits, non-root UID, no docker socket, workers on
  an internal-only network. A tripped/zombie agent can't escalate, persist, exfil
  (except via the guardrail, which blocks it) or starve the host — just `docker kill`
  and it respawns.

## Deploy

```bash
cp env.example .env     # then fill REDIS_PASSWORD, SWARM_PROXIES, (optional) REVIEWER_API_KEY
# node-1:
NODE_NAME=artex-1 ./deploy.sh hub 3
# node-2 (REDIS_HOST=redisrelay, HUB_PRIVATE_IP=10.48.0.55 in its .env):
NODE_NAME=artex-2 ./deploy.sh edge 3
```

## Proofs (what to look for)

```bash
# plumbing up
docker compose ps

# dedup / collaboration — exactly one owner per task, skips logged
docker compose logs worker | grep -E "task_done|dedup_skip" | head

# guardrail blocks out-of-scope + fuzz, allows in-scope
curl -s localhost:8080/stats 2>/dev/null   # (only if published; else from a worker)
docker compose logs worker | grep demo_block_attempt

# proxy rotation — different exit IPs across workers
docker compose logs worker | grep -o 'exit_ip=[^ ]*' | sort -u

# isolation — kill one worker, the rest keep going; it respawns
docker kill swarm-worker-2 ; sleep 3 ; docker compose ps

# SOC alerts
docker compose logs soc | tail
```
