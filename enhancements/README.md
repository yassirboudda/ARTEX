# Enhancements — Paris AI Cybersecurity Hackathon 2026

This directory holds the work added on top of upstream **ARTEX** for the Paris AI
Cybersecurity Hackathon (12 December 2026), built around the **Cairn** agent kernel
([oritera/Cairn](https://github.com/oritera/Cairn), AGPL-3.0). Upstream ARTEX is unchanged;
everything here is additive. See [`../CREDITS.md`](../CREDITS.md) for attribution and
[`../REFERENCES.md`](../REFERENCES.md) for prior art and reading.

## What's here

| Module | What it is | Posture |
|---|---|---|
| [`tsecbench-cairn/`](tsecbench-cairn/) | A Cairn-kernel agent + adapter + runners for the **TSecBench** benchmark (Cybench and the open-book sets), plus the honest build-and-rank [PLAYBOOK](tsecbench-cairn/PLAYBOOK.md). | Offensive, **authorized sandbox only** |
| [`swarm/`](swarm/) | The **ARTEX/CAIRN swarm**: shared-bus dedup, a model router with a hard budget cap, container isolation, a SOC tail, and an **egress guardrail** that enforces scope and refuses to start if it can reach the scoring infrastructure. | Orchestration + safety |
| [`defense-broker/`](defense-broker/) | The **authorization-broker** defense: a default-deny `broker.authorize()` in front of every consequential banking operation, plus a honeypot with canary tokens and a SOC. This is the pattern that carried the hackathon defense. | Defensive |
| [`../knowledge/hackathon-2026/`](../knowledge/hackathon-2026/) | 45 **defensive** review playbooks (object-level authz, web-security hardening, evidence triage, agent/MCP harness review). | Defensive |

## Design in one paragraph

A **planner** (ARTEX's intent/worker model) decomposes a goal; the **Cairn kernel** runs
the OODA loop (Fact / Intent / Hint blackboard) per worker; a **swarm** fans workers across
nodes with a shared dedup set so each task is solved once; every byte of egress passes a
**guardrail** that enforces the authorized scope server-side. On defense, the same discipline
inverts: every consequential action is gated by a **default-deny broker** before it reaches
the protected resource, with deception (honeypot + canaries) and a SOC feeding alerts.

## Results — stated honestly

- **Hackathon defense: 99.27 / 100** (arena score, Half 1). Achieved with the broker pattern
  in [`defense-broker/`](defense-broker/) / the live bank. This is a hackathon-arena result,
  not a public benchmark row.
- **TSecBench: no leaderboard row is claimed here.** `tsecbench-cairn/` is the engineering —
  the harness that lists → solves → submits → closes challenges. A *ranked* result requires a
  real hosted run under the operator's own TSecBench agent id; none is asserted in this repo.
  If/when such a run happens, link the leaderboard entry as the proof.

## Safety / scope

The offensive modules (`tsecbench-cairn/`, `swarm/`) are for **systems you own or are
explicitly authorized to test** — a CTF/benchmark sandbox over its issued VPN, or your own
lab. This is the same authorized-use boundary as upstream ARTEX
([see the license section](../README.md#license-and-disclaimer)). The swarm's guardrail is a
hard, server-side control that **blocks the scoring/master infrastructure and refuses to start
if its scope overlaps it**. Not included in this repo, by deliberate choice: any mass /
unattended exploitation tooling aimed at third-party targets.
