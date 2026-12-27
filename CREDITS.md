# Credits & attribution

This repository is a fork that builds on several open-source projects. It is distributed
under **AGPL-3.0** (see [LICENSE](LICENSE)); upstream copyrights and notices are preserved.

## ARTEX (the base platform)

- **Original author:** [Autumn-27](https://github.com/Autumn-27).
- **Community continuation:** [BaaRai/ARTEX](https://github.com/BaaRai/ARTEX) — the actively
  maintained upstream this repo is forked from. Author on X: [@racem_m3lm](https://x.com/racem_m3lm).
- **This fork:** adds the Paris AI Cybersecurity Hackathon 2026 work under
  [`enhancements/`](enhancements/) and [`knowledge/hackathon-2026/`](knowledge/hackathon-2026/).
  Upstream ARTEX source is unchanged.
- License: AGPL-3.0.

## Cairn (the agent kernel)

- [oritera/Cairn](https://github.com/oritera/Cairn) — the blackboard/OODA agent kernel used by
  the TSecBench harness in [`enhancements/tsecbench-cairn/`](enhancements/tsecbench-cairn/).
  Vendored by reference as a git submodule at [`third_party/cairn`](third_party/cairn) and
  pulled by the bootstrap script.
- License: AGPL-3.0.

## Strix

- [Strix](https://github.com/usestrix/strix) — referenced by the operations/report tooling
  that accompanied this project. Not redistributed here; linked only.

## Knowledge data

- The packs under [`knowledge/data/`](knowledge/data/) (MITRE ATT&CK, OWASP WSTG, MITRE CWE)
  are distributed under their own terms — see [`knowledge/NOTICE`](knowledge/NOTICE).
- The defensive playbooks under [`knowledge/hackathon-2026/`](knowledge/hackathon-2026/) are
  original to this project and cite their external public sources inline (PortSwigger Web
  Security Academy, Intigriti, OWASP, MITRE). See
  [`knowledge/hackathon-2026/NOTE.md`](knowledge/hackathon-2026/NOTE.md).

## Reading / prior art

See [`REFERENCES.md`](REFERENCES.md). Techniques referenced from third-party books or
copyrighted material are cited there, not reproduced.
