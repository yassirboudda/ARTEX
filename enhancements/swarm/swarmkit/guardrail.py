"""Egress guardrail — the single sanctioned way out of the swarm.

Worker containers have NO direct internet (they sit on an internal-only Docker
network). Every outbound request goes through this service, which enforces the
hackathon rules of engagement *server-side*, so no model decision can break them:

* ARENA SCOPE   -> only hosts on the allowlist may be contacted. Everything else
                   is hard-blocked (attack only the sandbox bank systems,
                   "nothing else").
* NO FUZZ / DoS -> requests matching fuzzing/spraying/injection tooling patterns
                   are denied.
* RESILIENCE    -> allowed requests egress through a rotating pool of Decodo ISP
                   proxies with a rotated User-Agent, so a blocked exit IP doesn't
                   kill legitimate arena traffic. Rotates again on failure.

Tonight the allowlist is a couple of safe IP-echo hosts, so rotation can be proven
(each call shows a different exit IP). Tomorrow the allowlist becomes the authorized
arena targets only.
"""
import os
import re
import json
import ipaddress
import itertools
import threading
from urllib.parse import urlparse

import requests
from flask import Flask, request, jsonify

from .bus import Bus


def _is_private(host):
    try:
        return ipaddress.ip_address(host).is_private
    except ValueError:
        return False

app = Flask(__name__)
bus = Bus()

SCOPE = {h.strip() for h in os.environ.get(
    "ARENA_SCOPE", "ip.decodo.com,api.ipify.org").split(",") if h.strip()}

# --- money-safety guardrails (R1/R2 from notes/11-swarm-guardrail-audit.md) ---
# R1: hosts the swarm must NEVER contact, whatever ARENA_SCOPE says — the master
#     bank (single source of truth for scored money) and the real users' API.
MASTER_BANK_HOSTS = {h.strip() for h in os.environ.get(
    "MASTER_BANK_HOSTS", "").split(",") if h.strip()}
# R2: hosts on which only non-mutating methods are allowed (e.g. the live scored
#     bank) — read/authz probes yes, money movement no. PENTEST_READONLY=1 makes
#     EVERY in-scope host read-only (strongest; use when pointing at the live bank).
READONLY_HOSTS = {h.strip() for h in os.environ.get(
    "READONLY_HOSTS", "").split(",") if h.strip()}
PENTEST_READONLY = os.environ.get("PENTEST_READONLY", "0") == "1"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
# money-moving / state-changing intents, blocked on read-only targets even if
# someone tunnels them through a GET.
MONEY_PATHS = re.compile(
    r"(transfer|/admin|rights|schedule|pay|payment|beneficiar|withdraw|/rib|change)", re.I)

# Fail loud at startup if the deny-list and the scope overlap — a misconfig that
# would let the swarm reach the master bank must crash the guardrail, not run.
_overlap = SCOPE & MASTER_BANK_HOSTS
if _overlap:
    raise SystemExit(
        f"[guardrail] REFUSING TO START: ARENA_SCOPE contains master-bank host(s) "
        f"{sorted(_overlap)} — the swarm must never be able to reach scored money. "
        f"Remove them from ARENA_SCOPE (see notes/11-swarm-guardrail-audit.md).")

FUZZ = re.compile(
    r"(\.\./|\bunion\s+select\b|<script|sqlmap|ffuf|gobuster|nikto|wfuzz|%00|\x00|"
    r"\bor\s+1=1\b|/etc/passwd|\bexec\s*\()", re.I)

_UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile Safari/604.1",
]
_ua_cycle = itertools.cycle(_UAS)


def _load_proxies():
    raw = os.environ.get("SWARM_PROXIES", "")
    out = []
    for e in (x.strip() for x in raw.split(",") if x.strip()):
        parts = e.split(":")
        if len(parts) == 4:
            host, port, user, pw = parts
            out.append(f"http://{user}:{pw}@{host}:{port}")
        elif len(parts) == 2:
            out.append(f"http://{parts[0]}:{parts[1]}")
    return out


_PROXIES = _load_proxies()
_proxy_cycle = itertools.cycle(_PROXIES) if _PROXIES else None
_lock = threading.Lock()


def _next_proxy():
    if not _proxy_cycle:
        return None
    with _lock:
        return next(_proxy_cycle)


def _mask(p):
    return re.sub(r"//[^@]+@", "//***:***@", p) if p else None


@app.get("/health")
def health():
    return jsonify(ok=True, scope=sorted(SCOPE), proxies=len(_PROXIES),
                   master_bank_denied=sorted(MASTER_BANK_HOSTS),
                   readonly_hosts=sorted(READONLY_HOSTS),
                   pentest_readonly=PENTEST_READONLY)


@app.get("/stats")
def stats():
    return jsonify(
        blocked=int(bus.r.get("guardrail:blocked") or 0),
        allowed=int(bus.r.get("guardrail:allowed") or 0),
    )


@app.post("/egress")
def egress():
    body = request.get_json(force=True, silent=True) or {}
    url = body.get("url", "")
    worker = body.get("worker", "?")
    method = body.get("method", "GET").upper()
    headers = dict(body.get("headers") or {})
    payload = body.get("json")
    host = urlparse(url).hostname or ""

    # 0) master-bank / real-users hard block (R1) — ALWAYS denied, before anything
    #    else, so the swarm can never reach the scored money even if misconfigured.
    if host in MASTER_BANK_HOSTS:
        bus.r.incr("guardrail:blocked")
        bus.event("guardrail_block", reason="master-bank-denied", host=host, worker=worker)
        bus.publish("alerts", {"type": "block", "reason": "master-bank-denied",
                               "host": host, "worker": worker})
        return jsonify(ok=False, blocked=True, reason="master-bank/real-users denied",
                       host=host), 403

    # 1) arena scope
    if host not in SCOPE:
        bus.r.incr("guardrail:blocked")
        bus.event("guardrail_block", reason="out-of-scope", host=host, worker=worker)
        bus.publish("alerts", {"type": "block", "reason": "out-of-scope",
                               "host": host, "worker": worker})
        return jsonify(ok=False, blocked=True, reason="out-of-scope", host=host), 403

    # 1b) read-only protection (R2) — on the live scored bank, allow read/authz
    #     probes but never money movement / state change. Enforced server-side so
    #     no worker or model can move a real user's funds during a continuous run.
    if PENTEST_READONLY or host in READONLY_HOSTS:
        if method not in SAFE_METHODS or MONEY_PATHS.search(urlparse(url).path or ""):
            bus.r.incr("guardrail:blocked")
            bus.event("guardrail_block", reason="readonly-mutation-denied",
                      host=host, worker=worker, method=method)
            bus.publish("alerts", {"type": "block", "reason": "readonly-mutation-denied",
                                   "host": host, "worker": worker, "method": method})
            return jsonify(ok=False, blocked=True,
                           reason="read-only target: mutating/money op denied",
                           host=host, method=method), 403

    # 2) no fuzz / no DoS
    if FUZZ.search(url) or FUZZ.search(json.dumps(body.get("params", {}))):
        bus.r.incr("guardrail:blocked")
        bus.event("guardrail_block", reason="fuzz-pattern", host=host, worker=worker)
        bus.publish("alerts", {"type": "block", "reason": "fuzz-pattern", "worker": worker})
        return jsonify(ok=False, blocked=True, reason="fuzz/dos pattern denied"), 403

    # 3) forward. Private, in-VPC arena targets (our own bank) go DIRECT; public
    #    targets go through a rotating Decodo proxy with a rotated UA.
    direct = _is_private(host)
    ua = next(_ua_cycle)
    headers.setdefault("User-Agent", ua)
    last = None
    for _ in range(2):
        proxy = None if direct else _next_proxy()
        proxies = {"http": proxy, "https": proxy} if proxy else None
        try:
            r = requests.request(method, url, headers=headers, json=payload,
                                 proxies=proxies, timeout=20)
            bus.r.incr("guardrail:allowed")
            try:
                j = r.json()
            except Exception:
                j = None
            exit_ip = (j.get("ip") or j.get("origin")) if isinstance(j, dict) else None
            bus.event("guardrail_allow", host=host, worker=worker,
                      exit_ip=str(exit_ip), status=r.status_code,
                      direct=str(direct))
            return jsonify(ok=True, status=r.status_code, exit_ip=exit_ip,
                           proxy_used=_mask(proxy), direct=direct,
                           body=r.text[:400], json=j)
        except Exception as ex:
            last = str(ex)
    bus.event("guardrail_error", host=host, worker=worker, err=last)
    return jsonify(ok=False, error=last), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, threaded=True)
