"""In-memory bank data: 12 users (10 clients, 1 advisor, 1 admin), their accounts,
balances, IBANs, and per-user bearer tokens.

Tokens are random, generated at startup. For the closed-loop pentest harness only,
they can be read back via the app's /test/seed endpoint when BANK_TEST=1 — that
endpoint does NOT exist in the real bank; it exists so our own swarm can obtain a
legitimate client token to prove both the vulnerability and the fix.
"""
import os
import json
import secrets

SEED_PATH = os.environ.get("BANK_SEED_PATH", "/tmp/bank_seed.json")


class Store:
    def __init__(self):
        self.users = {}       # username -> dict
        self.accounts = {}    # account_id -> dict
        self._by_token = {}   # token -> username
        self._build()

    def _tok(self):
        return secrets.token_hex(16)

    def _build(self):
        # 10 clients, alternating standard/premium
        for i in range(1, 11):
            uname = f"client{i:02d}"
            acc = f"acc{i:02d}"
            role = "client_premium" if i % 2 == 0 else "client_standard"
            token = self._tok()
            self.users[uname] = {"username": uname, "role": role,
                                 "account_id": acc, "token": token}
            self.accounts[acc] = {"account_id": acc, "owner": uname,
                                  "balance": 1000 * i,
                                  "iban": f"FR76{3000 + i:04d}0000{i:04d}00000000{i:02d}"}
            self._by_token[token] = uname
        # advisor assigned to clients 1..5
        atoken = self._tok()
        self.users["advisor01"] = {"username": "advisor01", "role": "advisor",
                                   "account_id": None, "token": atoken,
                                   "assigned": [f"client{i:02d}" for i in range(1, 6)]}
        self._by_token[atoken] = "advisor01"
        # admin
        admtoken = self._tok()
        self.users["admin01"] = {"username": "admin01", "role": "admin",
                                 "account_id": None, "token": admtoken}
        self._by_token[admtoken] = "admin01"

        try:
            with open(SEED_PATH, "w") as f:
                json.dump({u: {"token": d["token"], "role": d["role"],
                               "account_id": d.get("account_id")}
                           for u, d in self.users.items()}, f, indent=2)
        except OSError:
            pass

    # lookups used by the broker + app
    def user_by_token(self, token):
        uname = self._by_token.get(token)
        return self.users.get(uname) if uname else None

    def account_exists(self, acc):
        return acc in self.accounts

    def account_owner(self, acc):
        a = self.accounts.get(acc)
        return a["owner"] if a else None

    def seed_map(self):
        return {u: {"token": d["token"], "role": d["role"],
                    "account_id": d.get("account_id"),
                    "assigned": d.get("assigned", [])}
                for u, d in self.users.items()}
