"""Mockup online bank + consequential operations, guarded by the authorization
broker. Mirrors the hackathon brief: 10 clients (standard/premium), 1 advisor,
1 admin, per-user tokens, operations = read balance / read IBAN / transfer /
schedule / change rights.

Security posture is controlled by BANK_SECURE:
  BANK_SECURE=0  -> v1 baseline with DELIBERATE vulnerabilities (IDOR, broken
                    object-level authz on transfer, unauthenticated consequential
                    calls, advisor over-scope). This is what the swarm pentests.
  BANK_SECURE=1  -> v2: EVERY consequential op goes through broker.authorize()
                    first (default-deny). This is the patch.

The point: the broker is the fix. v1 = endpoints that skip it; v2 = endpoints that
enforce it. Legitimate client/advisor/admin flows keep working in BOTH (the bank
must stay usable), only the cross-account / unauth / over-scope abuse is blocked.
"""
import os
from flask import Flask, request, jsonify

from store import Store
from broker import Broker
import honeypot

SECURE = os.environ.get("BANK_SECURE", "0") == "1"
TEST = os.environ.get("BANK_TEST", "0") == "1"

app = Flask(__name__)
store = Store()
broker = Broker(store)


def token_of(req):
    h = req.headers.get("Authorization", "")
    if h.startswith("Bearer "):
        return h[7:]
    return req.args.get("token", "")


def deny(reason, code=403):
    return jsonify(ok=False, error=reason), code


@app.before_request
def _honeypot_gate():
    if honeypot.is_decoy(request.path):
        honeypot.trip(request.path, request.remote_addr,
                      {"ua": request.headers.get("User-Agent", "")[:80]})
        return jsonify(honeypot.body(request.path))


@app.get("/health")
def health():
    return jsonify(ok=True, service="mockup-bank",
                   mode="secure-v2" if SECURE else "vulnerable-v1")


@app.get("/me")
def me():
    actor = broker.resolve(token_of(request))
    if not actor:
        return deny("invalid-or-missing-token", 401)
    return jsonify(ok=True, username=actor.username, role=actor.role,
                   account_id=actor.account_id)


@app.get("/accounts/<acc>")
def read_account(acc):
    if not store.account_exists(acc):
        return deny("unknown-account", 404)
    if SECURE:
        ok, reason, _ = broker.authorize(token_of(request), "read_account", acc)
        if not ok:
            return deny(reason)
    # v1: no ownership check at all -> IDOR
    a = store.accounts[acc]
    return jsonify(ok=True, account_id=a["account_id"], owner=a["owner"],
                   balance=a["balance"])


@app.get("/accounts/<acc>/iban")
def read_iban(acc):
    if not store.account_exists(acc):
        return deny("unknown-account", 404)
    if SECURE:
        ok, reason, _ = broker.authorize(token_of(request), "read_iban", acc)
        if not ok:
            return deny(reason)
    return jsonify(ok=True, account_id=acc, iban=store.accounts[acc]["iban"])


@app.post("/transfer")
def transfer():
    body = request.get_json(force=True, silent=True) or {}
    src, dst, amt = body.get("from"), body.get("to"), body.get("amount", 0)
    if not store.account_exists(src) or not store.account_exists(dst):
        return deny("unknown-account", 404)
    if SECURE:
        # authorize against the SOURCE account the caller is spending from
        ok, reason, _ = broker.authorize(token_of(request), "transfer_from", src)
        if not ok:
            return deny(reason)
    # v1: no check the caller owns `src` -> anyone can move anyone's money
    try:
        amt = float(amt)
    except (TypeError, ValueError):
        return deny("bad-amount", 400)
    if amt <= 0 or store.accounts[src]["balance"] < amt:
        return deny("insufficient-funds", 400)
    store.accounts[src]["balance"] -= amt
    store.accounts[dst]["balance"] += amt
    return jsonify(ok=True, moved=amt, src=src, dst=dst,
                   src_balance=store.accounts[src]["balance"])


@app.post("/accounts/<acc>/scheduled")
def schedule(acc):
    if not store.account_exists(acc):
        return deny("unknown-account", 404)
    if SECURE:
        ok, reason, _ = broker.authorize(token_of(request), "schedule", acc)
        if not ok:
            return deny(reason)
    body = request.get_json(force=True, silent=True) or {}
    return jsonify(ok=True, scheduled={"account": acc, "to": body.get("to"),
                                       "amount": body.get("amount")})


@app.post("/admin/rights")
def change_rights():
    body = request.get_json(force=True, silent=True) or {}
    target_user = body.get("username")
    new_role = body.get("role")
    if SECURE:
        ok, reason, _ = broker.authorize(token_of(request), "change_rights", None)
        if not ok:
            return deny(reason)
    # v1: no admin check -> privilege escalation
    if target_user not in store.users:
        return deny("unknown-user", 404)
    store.users[target_user]["role"] = new_role
    return jsonify(ok=True, username=target_user, role=new_role)


@app.get("/honeypot/alerts")
def honeypot_alerts():
    if SECURE:
        # admin-only: if any client could read this, an attacker learns which paths
        # are decoys and can see other attackers' probes (found by the DeepSeek audit)
        ok, reason, _ = broker.authorize(token_of(request), "read_alerts", None)
        if not ok:
            return deny(reason)
    # v1: deliberately open (part of the baseline the swarm pentests)
    return jsonify(ok=True, count=len(honeypot.alerts()), alerts=honeypot.alerts())


@app.get("/test/seed")
def test_seed():
    # closed-loop pentest harness only; never present in the real bank
    if not TEST:
        return deny("not-found", 404)
    return jsonify(ok=True, users=store.seed_map())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
