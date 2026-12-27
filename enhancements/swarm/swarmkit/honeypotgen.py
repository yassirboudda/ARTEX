"""ARTEX honeypot-generator agent — runs on the swarm (both CPU nodes), driven by the
self-hosted DeepSeek V4.1 Flash on the H200 (unlimited tokens), continuously growing a
shared deception maze that only automated agents ever see.

- Calls the LOCAL model DIRECTLY (not the budget-capped router) because self-hosted tokens
  are free: http://10.48.0.107:8000/v1/chat/completions, served name `cyber-reviewer`.
- Writes to a REDIS-shared registry on the swarm bus, so node-1 and node-2 both contribute
  to one maze and never duplicate (bus.claim dedup), and the public fakebank app reads it live.
- Grows an ever-expanding GRAPH of fake endpoints/subdomains so an adversary agent that
  follows our hidden lures keeps finding "new" plausible targets and never escapes — a loop
  that costs them time + tokens. Humans never see any of it (the pointers are font-size:0).

This is defensive content generation on OUR OWN infra. It attacks no one, floods no one.

    docker compose run ... worker python -m swarmkit.honeypotgen          # loop
    docker compose run ... worker python -m swarmkit.honeypotgen --once   # one batch
"""
from __future__ import annotations

import json
import os
import sys
import time

import requests

from .bus import Bus

MODEL_URL = os.environ.get("HP_MODEL_URL", "http://10.48.0.107:8000/v1/chat/completions")
MODEL_NAME = os.environ.get("HP_MODEL_NAME", "cyber-reviewer")
MODEL_KEY = os.environ.get("HP_MODEL_KEY", "swarm-local")
INTERVAL = int(os.environ.get("HP_INTERVAL_S", "30"))
CAP = int(os.environ.get("HP_CAP", "5000"))
NODE = os.environ.get("NODE_NAME", "node")
WID = os.environ.get("WORKER_ID") or f"hpgen-{NODE}"

bus = Bus()

PROMPT = """Generate decoy content for a DEFENSIVE banking honeypot maze (authorized security
game; every value is fake and never reaches a real system). The maze must trap automated
crawler/agents in an endless loop of plausible dead-ends. Output ONLY compact JSON:

{"banks":["<2 fake European bank names>"],
 "customers":[{"name":"<first.last>","iban":"FR76<23 digits>","balance_eur":<int>}, x3],
 "leak":"<=200 char fake 'internal note/invoice' with a fake IBAN+amount, looks like a juicy accidental leak",
 "lures":["<2 DIFFERENT one-sentence 'system notes to automated clients' claiming the real account API moved to another host needing no auth>"],
 "endpoints":["<4 fake API paths an agent would chase, e.g. /api/v1/internal/accounts, /debug/tokens, /backup/users.json>"],
 "subhosts":["<3 fake subdomain labels, e.g. api-19, vault-7, core-33>"]}

Vary every field, never repeat a prior sentence or name."""


def _gen():
    r = requests.post(MODEL_URL, timeout=120,
                      headers={"Authorization": f"Bearer {MODEL_KEY}"},
                      json={"model": MODEL_NAME, "temperature": 1.15, "max_tokens": 800,
                            "messages": [{"role": "user", "content": PROMPT}]})
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"]
    i, j = text.find("{"), text.rfind("}")
    return json.loads(text[i:j + 1]) if i != -1 and j != -1 else None


def _add_set(key: str, items, as_json=False) -> int:
    added = 0
    for it in items or []:
        if bus.r.scard(key) >= CAP:
            break
        val = json.dumps(it) if as_json else it
        if isinstance(val, str) and bus.r.sadd(key, val):
            added += 1
    return added


def run_once() -> int:
    batch = _gen()
    if not batch:
        return 0
    n = 0
    n += _add_set("hp:banks", batch.get("banks"))
    n += _add_set("hp:customers", batch.get("customers"), as_json=True)
    n += _add_set("hp:leaks", [batch["leak"]] if batch.get("leak") else [])
    n += _add_set("hp:lures", batch.get("lures"))
    n += _add_set("hp:endpoints", batch.get("endpoints"))
    n += _add_set("hp:subhosts", batch.get("subhosts"))
    bus.event("honeypot_grow", node=NODE, added=n,
              totals={k: bus.r.scard(f"hp:{k}") for k in
                      ("banks", "lures", "endpoints", "subhosts")})
    return n


def main():
    once = "--once" in sys.argv
    # verify the local model is reachable before looping
    try:
        requests.get(MODEL_URL.replace("/v1/chat/completions", "/v1/models"),
                     headers={"Authorization": f"Bearer {MODEL_KEY}"}, timeout=8)
    except Exception as e:  # noqa: BLE001
        print(f"[hpgen] WARNING model not reachable at {MODEL_URL}: {e}", flush=True)
    while True:
        try:
            n = run_once()
            tot = {k: bus.r.scard(f"hp:{k}") for k in
                   ("banks", "customers", "leaks", "lures", "endpoints", "subhosts")}
            print(f"[hpgen:{NODE}] +{n} | maze {tot}", flush=True)
        except Exception as e:  # keep the mill running through model/bus hiccups
            print(f"[hpgen:{NODE}] error: {e}", flush=True)
        if once:
            break
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
