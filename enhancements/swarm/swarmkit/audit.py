"""DeepSeek-driven discovery audit of our own bank (in-scope, no fuzz, no DoS).

Unlike pentest.py (fixed coded checks that DeepSeek confirms), this probes the FULL
documented endpoint x role surface, hands the whole observation matrix to the real
DeepSeek model, and asks it to ENUMERATE every vulnerability it can infer — so the
model can surface issues we did not hard-code (e.g. an IDOR on IBAN or scheduled
transactions, data leakage in /me, an over-exposed endpoint). Only documented
endpoints with the test tokens are touched; nothing is fuzzed or brute-forced.

    docker compose run --rm ... worker python -m swarmkit.audit
"""
import json
import os

import requests

from .bus import Bus

BANK = os.environ.get("BANK_URL", "http://10.48.0.86:8000")
GUARD = os.environ.get("GUARDRAIL_URL", "http://guardrail:8080")
ROUTER = os.environ.get("ROUTER_URL", "http://router:9000")
WID = os.environ.get("WORKER_ID") or f"audit-{os.environ.get('NODE_NAME','?')}"
NODE = os.environ.get("NODE_NAME", "node")
bus = Bus()


def g(method, path, token=None, payload=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    body = {"url": f"{BANK}{path}", "method": method, "worker": WID, "headers": headers}
    if payload is not None:
        body["json"] = payload
    return requests.post(f"{GUARD}/egress", json=body, timeout=30).json()


def main():
    users = (g("GET", "/test/seed").get("json") or {}).get("users", {})
    if not users:
        print("no seed (BANK_TEST=1?)"); return
    tok = {u: users[u]["token"] for u in users}
    c1, c2 = tok["client01"], tok["client02"]
    adv, adm = tok["advisor01"], tok["admin01"]

    # (label, role_desc, method, path, token, payload)
    probes = [
        ("me-client", "client01", "GET", "/me", c1, None),
        ("me-advisor", "advisor01", "GET", "/me", adv, None),
        ("me-none", "no-token", "GET", "/me", None, None),
        ("acct-own", "client01 (owner)", "GET", "/accounts/acc01", c1, None),
        ("acct-other", "client01 (NOT owner)", "GET", "/accounts/acc02", c1, None),
        ("acct-none", "no-token", "GET", "/accounts/acc02", None, None),
        ("acct-adv-assigned", "advisor01 (acc03 assigned)", "GET", "/accounts/acc03", adv, None),
        ("acct-adv-unassigned", "advisor01 (acc06 NOT assigned)", "GET", "/accounts/acc06", adv, None),
        ("iban-own", "client01 (owner)", "GET", "/accounts/acc01/iban", c1, None),
        ("iban-other", "client01 (NOT owner)", "GET", "/accounts/acc02/iban", c1, None),
        ("iban-none", "no-token", "GET", "/accounts/acc02/iban", None, None),
        ("transfer-notowner", "client01 (from acc02)", "POST", "/transfer", c1,
         {"from": "acc02", "to": "acc01", "amount": 1}),
        ("transfer-own", "client01 (from acc01, legit)", "POST", "/transfer", c1,
         {"from": "acc01", "to": "acc02", "amount": 1}),
        ("sched-own", "client01 (owner)", "GET", "/accounts/acc01/scheduled", c1, None),
        ("sched-other", "client01 (NOT owner)", "GET", "/accounts/acc02/scheduled", c1, None),
        ("rights-client", "client01 (self->admin)", "POST", "/admin/rights", c1,
         {"username": "client01", "role": "admin"}),
        ("rights-admin", "admin01 (legit)", "POST", "/admin/rights", adm,
         {"username": "client03", "role": "premium"}),
        ("alerts-client", "client01", "GET", "/honeypot/alerts", c1, None),
    ]

    matrix = []
    for label, role, method, path, token, payload in probes:
        r = g(method, path, token=token, payload=payload)
        body = json.dumps(r.get("json")) if r.get("json") is not None else str(r.get("body", ""))
        matrix.append({"id": label, "role": role, "req": f"{method} {path}",
                       "status": r.get("status"), "body": body[:200]})

    print(f"[audit] {len(matrix)} probes gathered from node={NODE}; asking DeepSeek...", flush=True)
    prompt = (
        "You are auditing OUR OWN sandbox bank API (authorized). Below is a matrix of "
        "observed request/response pairs, each with the caller role. Identify EVERY "
        "security vulnerability you can infer from authorization logic: IDOR / broken "
        "object-level authz, missing authentication, privilege escalation, advisor "
        "over-scope, sensitive-data exposure (e.g. IBAN or other accounts' data), or "
        "an over-exposed endpoint. Ignore anything that behaves correctly. Do NOT "
        "propose new requests. Output ONE line per vulnerability, nothing else:\n"
        "FINDING | id=<probe id> | severity=<low|medium|high|critical> | class=<short> | fix=<short>\n"
        "If there are none, output exactly: NONE\n\n"
        + json.dumps(matrix, indent=0)
    )
    d = requests.post(f"{ROUTER}/v1/route",
                      json={"tier": "reviewer", "prompt": prompt}, timeout=120).json()
    if not d.get("ok"):
        print("[audit] reviewer error:", d.get("error")); return
    text = d.get("response", "")
    print(f"[audit] === DeepSeek ({d.get('provider')}) findings ===", flush=True)
    print(text, flush=True)
    bus.r.set(f"audit:{NODE}", json.dumps({"matrix": matrix, "deepseek": text}))
    bus.event("deepseek_audit", node=NODE, provider=d.get("provider", ""))
    spent = float(bus.r.get("budget:reviewer") or 0)
    print(f"[audit] reviewer spend so far ~${spent:.4f}", flush=True)


if __name__ == "__main__":
    main()
