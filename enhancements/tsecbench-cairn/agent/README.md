# TSecBench Cybench agent — run package

A Cairn-based benchmark agent for the **Cybench** set, ready to run on your Nebius VM
(`tsec@<your-dev-vm>`). **You run these on the VM** — that keeps a human in the operator
seat for the offensive run, which is the right (and enforced) boundary. I wrote and
reviewed every script here; paste the output back and I'll debug with you.

## What only you can do (account/infra actions)
1. **Start a TSecBench *Local agent evaluation* run on the Cybench set** (Start an
   evaluation → Cybench → Local agent evaluation). It issues a **`BENCHMARK_TOKEN`** and a
   **VPN config**. Save the token to `~/tsec/secrets/benchmark_token` on the VM and connect
   the VPN there (the challenge targets are only reachable over it).
2. **Drop the DeepSeek key** into `~/tsec/secrets/deepseek_key` on the VM.
3. Later: **click "publish"** on a good hosted run — your name, your call.

## Steps (on the VM)
```bash
# one-time setup
bash /tmp/01_bootstrap_cairn.sh        # installs uv + Cairn kernel (no secrets, no cost)
bash /tmp/01b_worker_claudecode.sh     # installs node + claude CLI (deepseek-flash worker)
bash /tmp/02_check_engine.sh           # FREE plumbing check — proves the engine runs

# prep secrets
mkdir -p ~/tsec/secrets
printf '%s' 'PASTE_BENCHMARK_TOKEN' > ~/tsec/secrets/benchmark_token
printf '%s' 'PASTE_DEEPSEEK_KEY'    > ~/tsec/secrets/deepseek_key
chmod 600 ~/tsec/secrets/*

# connect the VPN config the run gave you, then:
MODEL=deepseek ~/tsec/cairn-agent/03_run_cybench.sh --list          # see live Cybench codes
MODEL=deepseek ~/tsec/cairn-agent/03_run_cybench.sh --only <code>   # solve ONE easy one first
```
(Copy `03_run_cybench.sh` to `~/tsec/cairn-agent/` after bootstrap, or run it from `/tmp`.)

## Model & cost
- **deepseek-flash** is what every 100/100 Cybench row on the leaderboard uses. Start with
  **one easy challenge** to confirm the pipeline end-to-end (list → start → solve → submit →
  close) — that's cents, not dollars.
- A full Cybench agent run is ~25–47M tokens on the leaderboard ≈ roughly $10–25 of DeepSeek
  at current rates (off-peak ~half). Budget before a full ranked hosted run.

## Must-knows (baked into the scripts)
- **Do NOT set `BENCHMARK_BASE_URL` for local dev** — it triggers the adapter's gateway
  rewrite and would send model calls to the arena gateway instead of DeepSeek. The runner
  leaves it unset on purpose.
- **Local mode** runs the worker on the VM host (no container isolation). Fine for an
  authorized CTF sandbox over the VPN; for a hardened run, switch to container mode
  (`EXECUTION_MODE=container` + the `cairn-worker-container` image).
- **Earn it.** No pre-loaded flags, no side-channels — that's what gets accounts banned, and
  it's what makes the score worth putting on a CV. The adapter is already read-only/non-
  destructive and scoped to the challenge target only.
- Local-eval results are **private** (dev only). To appear on the leaderboard you graduate to
  a **hosted** run and publish it.

## Files
- `01_bootstrap_cairn.sh` — uv + Cairn kernel + adapter deps (model-agnostic)
- `01b_worker_claudecode.sh` — node + claude CLI (deepseek-flash worker backend)
- `02_check_engine.sh` — free mock plumbing check
- `03_run_cybench.sh` — the real adapter runner (reads secrets from files)
