"""Multi-provider model router (OpenAI-ish gateway).

The swarm "moves smart" across several model providers:

* worker tier  -> the self-hosted abliterated models on our own GPUs (open bar,
                  attached tomorrow). Tonight there are no GPUs, so this tier is a
                  mock so the plumbing can be proven.
* reviewer tier -> scarce, metered API models (DeepSeek V4.1 Pro, Kimi K3.1 Pro via
                  Nebius Token Factory). Guarded by a hard concurrency=1 limit and a
                  USD budget cap so a ~$2 key cannot be burned by the whole swarm.
                  Only a single designated reviewer agent is allowed to call this.
"""
import os
import threading
from flask import Flask, request, jsonify

from .bus import Bus

app = Flask(__name__)
bus = Bus()

PROVIDERS = {
    "worker": {
        "name": os.environ.get("WORKER_MODEL", "selfhosted-mock"),
        "mode": "mock",  # becomes "api"/"local" when GPUs come online tomorrow
    },
    "reviewer": {
        "name": os.environ.get("REVIEWER_MODEL", "deepseek-v4.1-pro"),
        "mode": "api" if os.environ.get("REVIEWER_API_KEY") else "mock",
        "endpoint": os.environ.get("REVIEWER_ENDPOINT", ""),
        "budget_usd": float(os.environ.get("REVIEWER_BUDGET_USD", "2")),
        "max_concurrency": int(os.environ.get("REVIEWER_CONCURRENCY", "1")),
    },
}

_rev_lock = threading.Semaphore(PROVIDERS["reviewer"]["max_concurrency"])


@app.get("/health")
def health():
    return jsonify(
        ok=True,
        providers={k: {"name": v["name"], "mode": v["mode"]} for k, v in PROVIDERS.items()},
    )


@app.post("/v1/route")
def route():
    body = request.get_json(force=True, silent=True) or {}
    tier = body.get("tier", "worker")
    prompt = body.get("prompt", "")
    p = PROVIDERS.get(tier, PROVIDERS["worker"])

    if tier == "reviewer":
        spent = float(bus.r.get("budget:reviewer") or 0)
        if spent >= p["budget_usd"]:
            bus.event("router_budget_block", tier=tier, provider=p["name"], spent=spent)
            return jsonify(ok=False, error="reviewer budget exhausted",
                           provider=p["name"], spent_usd=spent), 429
        if not _rev_lock.acquire(blocking=False):
            return jsonify(ok=False, error="reviewer busy (concurrency=1)",
                           provider=p["name"]), 429
        try:
            if p["mode"] == "api":
                text, cost = _call_api(p, prompt)
                bus.r.incrbyfloat("budget:reviewer", cost)
            else:
                text = f"[MOCK reviewer:{p['name']}] peer-review of: {prompt[:120]}"
            bus.event("router_review", provider=p["name"], mode=p["mode"])
            return jsonify(ok=True, tier=tier, provider=p["name"], response=text)
        finally:
            _rev_lock.release()

    # worker tier
    text = f"[MOCK worker:{p['name']}] decision for: {prompt[:120]}"
    return jsonify(ok=True, tier=tier, provider=p["name"], response=text)


def _call_api(p, prompt):
    """Real reviewer call (DeepSeek/Kimi, OpenAI-compatible). Used tomorrow once a
    key is set; tonight mode=='mock' so this is not reached."""
    import requests

    headers = {
        "Authorization": f"Bearer {os.environ['REVIEWER_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": p["name"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 512,
    }
    r = requests.post(p["endpoint"], headers=headers, json=payload, timeout=60)
    r.raise_for_status()
    d = r.json()
    text = d["choices"][0]["message"]["content"]
    usage = d.get("usage", {})
    # rough cost estimate; refine with real per-token pricing tomorrow
    cost = (usage.get("total_tokens", 0) / 1_000_000) * 1.0
    return text, cost


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000, threaded=True)
