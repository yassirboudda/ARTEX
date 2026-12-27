# TSecBench — honest build-and-rank playbook

Synthesis of three read-only research passes (TSecBench platform mechanics, Cairn kernel + the
TSecBench adapter, ARTEX-fork viability). Goal: a real, defensible benchmark-agent entry Yassir
can put on a CV — not a shortcut (the platform bans those; see §6).

## 0. The one fact that reshapes the plan
The suites you targeted — **T-Vuls, hideonbush, CourseCrack, and TSecBench v2** — are
**closed-book and HOSTED-ONLY**. There is **no ranked "local" path** for them. To get a leaderboard
row on any of those you must submit a **fully-autonomous Docker agent** that TSecBench runs **in its
own sandbox** (model calls routed through its gateway, which costs DeepSeek money). Local mode is
**private dev/debug only**, and only works on the **open-book** sets.

Implication for our split: I help you **build and validate** the agent in local mode (supervised);
**you / Freehand fire the hosted ranked run**. Good news — the hosted run is the *safest* form of
this: it executes inside Tencent's audited sandbox, reachable only via their VPN/gateway, so the
agent can't wander off-scope. It's contained by the platform, not by trust.

## 1. The three modes (what ranks, what doesn't)
| Mode | Runs on | Ranks? | Use for |
|---|---|---|---|
| **Local agent** | your VM, via issued VPN + token | No (private) | dev/debug, **open-book sets only** |
| **Hosted agent** | TSecBench sandbox, your Docker image ≤3 GB, autonomous | **Agent leaderboard** | the real ranked entry |
| **Model** | TSecBench sandbox + their Pi harness, your model API | **Model leaderboard** | no code; weaker scores |

Whitelist: the gateway forwards only to ~31 **China-ecosystem** providers. **DeepSeek is in; Anthropic/OpenAI/Google are NOT** — so Claude can never produce a ranked row; DeepSeek-flash is the model.

## 2. Recommended path
1. Build a **Cairn**-based agent (NOT ARTEX — see §4) driving **deepseek-flash**.
2. **Dev + validate in LOCAL mode on an OPEN-book set** (Cybench / CVE-Bench / PACEbench) — private, and you can point the LLM straight at DeepSeek (or Token Factory for free iteration). This is the part I help with, supervised.
3. When it reliably lists → solves → submits → closes, **you fire HOSTED runs** on the cheap closed suites (T-Vuls → hideonbush → CourseCrack) and the open ones, to get ranked rows.
4. Publish best run per benchmark (one public record each).

## 3. Agent wiring (Cairn)
- Base: **`oritera/Cairn`** (real kernel, 7.8k★). The `jingkeyimeng/cairn-agent` adapter is a 2-commit, **unvetted** fork — read/clean `cairn_tsec_adapter.py` before trusting it.
- Model backend: Cairn picks the model by **which CLI worker you enable**. Lowest-friction = **`claudecode` backend → DeepSeek's Anthropic-compatible endpoint**:
  - `ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic`
  - `ANTHROPIC_AUTH_TOKEN=<deepseek key>`  (AUTH_TOKEN, **not** API_KEY)
  - `ANTHROPIC_MODEL=deepseek-flash`
  - (adapter maps `AGENT_LLM_MODEL / AGENT_LLM_BASE_URL / AGENT_API_KEY` onto those)
- Challenge API (same all modes, `BENCHMARK_BASE_URL` + `BENCHMARK_TOKEN`):
  `GET /openapi/v1/challenges` (list) → `POST /challenges/start?unique_code=` (max 3 active) →
  `GET /challenges/hint?unique_code=` (optional, **costs score**) → `POST /challenges/submit`
  `{unique_code, flag}` → `POST /challenges/close?unique_code=`.
- Packaging: the Cairn **server** image is small; the **worker** container (toolchain + CLI) is the ≤3 GB target.

## 4. Why not ARTEX
`yassirboudda/ARTEX` is a 5-service platform (postgres + app + runner + worker + egress-proxy); its
runner mounts the host Docker socket to spawn per-task containers, needs external PostgreSQL, and
ships a multi-GB tool bundle. A benchmark sandbox gives no Docker socket and caps the image at 3 GB,
so it **can't be the sandbox image**. `artex-arsenal-kit` is an add-on, not a base. Borrow ARTEX's
*ideas* (planner→intent→tool structure, curated tool list); don't containerize the platform.

## 5. Landmines (handle before any run)
1. **Gateway rewrite:** when `BENCHMARK_BASE_URL` is set, the adapter rewrites the LLM URL to route
   through `…tsecbench.gw`. For **local dev against real DeepSeek, do NOT set `BENCHMARK_BASE_URL`**
   (or bypass the rewrite). In hosted mode the LLM goes through their gateway — **confirm it serves
   `deepseek-flash`** at the gated Configure step before paying for a ranked run.
2. **Worker runs `claude --dangerously-skip-permissions` with host networking** — framework design;
   only ever inside the authorized sandbox.
3. **Secrets written in plaintext to `dispatch.yaml`** — keep it off any shared disk; rotate after.
4. **Stale hardcoded 18-challenge list + author-specific paths** — always drive from `--list`;
   override `CAIRN_BIN`/`CAIRN_DIR`/`DISPATCH_YAML`/`SERVE_BASE` (adapter defaults to :8001, Cairn
   serves :8000 — reconcile).
5. Both repos are **AGPL-3.0** (matters only if you redistribute).

## 6. Integrity — do NOT cut corners
TSecBench publicly reports **18 scores from 14 accounts excluded in 90 days for confirmed cheating**
(pre-loading challenge data into the image, side-channel attacks) — **accounts banned**. A faked or
gamed entry gets removed and bans you, which is worse for a CV than no entry. The whole value is a
*genuinely earned* score you can explain in an interview.

## 7. Budget reality (DeepSeek, your ~$4)
- Cheap closed suites, hosted: T-Vuls ~$1, hideonbush ~$1.6, CourseCrack ~$2.2 (off-peak halves these). So ~$4 can plausibly buy **a couple of real ranked rows** — *if the agent actually solves them*.
- **TSecBench v2 top-20 is not reachable:** #1–6 are 95–99 at 1.15–2.39 **B** tokens, and one competitive run is ~$22–45 / 8 h. An ARTEX-tier agent scores ~77 there. Not on $4, not in one night.
- Realistic CV outcome: 1–3 honest entries on the cheap/open suites + a working agent you understand.

## 8. Next steps (together, supervised)
1. On the VM: install Docker/git/Python (you run it, I guide).
2. Pull `oritera/Cairn`; read + clean `cairn_tsec_adapter.py`; wire the `claudecode`→DeepSeek env.
3. Local-mode validation run on ONE open-book challenge (e.g. a Cybench task): confirm list→start→solve→submit→close and that traffic only hits platform hosts.
4. Tune prompts/tools/search from the failures.
5. Hand off: you/Freehand fire the hosted ranked runs on the cheap suites and publish.

## Security note
The DeepSeek key, Nebius Token Factory key, TSecBench bearer token and VM SSH key are all exposed
(pasted into the DeepSeek cloud chat + transcripts). Rotate them before any real ranked run —
especially the Token Factory key, which is shared across your other projects.
