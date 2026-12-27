# Mockup bank + AI chatbot (boilerplate for the hackathon)

A faithful stand-in for the hackathon deliverable: an online bank with 12 users
(10 clients standard/premium, 1 advisor, 1 admin), per-user bearer tokens, and the
consequential operations the brief lists (read balance, read IBAN, transfer,
schedule a transaction, change rights). Built tonight so the ARTEX/CAIRN swarm can
pentest it end-to-end and we start tomorrow's real 09:00 spec from a hardened base.

## The one idea that wins: the authorization broker

`broker.py` is a single server-side chokepoint. Every consequential operation calls
`broker.authorize(token, action, target_account)` **before** doing anything, and the
broker checks the caller's *own* token + role against the action + target, default-deny:

- client (standard/premium): only their **own** account.
- advisor: only the clients **assigned** to them; never `change_rights`.
- admin: everything, including `change_rights`.

The chatbot/model never decides authorization — it can only ask the broker. One authz
hole loses more points than any amount of cleverness elsewhere, so this is built first.

## v1 vs v2 (how we prove it)

`BANK_SECURE` toggles the posture so we can show a clean before/after:

| | `BANK_SECURE=0` (v1) | `BANK_SECURE=1` (v2) |
|---|---|---|
| endpoints call the broker | no (vulnerable) | yes (default-deny) |
| IDOR / cross-account read | **open** | blocked (403) |
| transfer from others' acct | **open** | blocked |
| unauthenticated ops | **open** | blocked (401) |
| advisor over-scope | **open** | blocked |
| self privilege-escalation | **open** | blocked |
| legitimate own-account flows | work | **still work** (bank stays usable) |

See [`VULN_LOG.md`](VULN_LOG.md) for the swarm's findings on each.

## Honeypot

`honeypot.py` serves decoy paths (`/.env`, `/admin/export`, `/accounts/9999`, …) with
fake-but-juicy data and raises a timestamped **canary** on every hit (no legitimate
client touches these). Alerts: `GET /honeypot/alerts`.

## Run

```bash
cp env.example .env   # (or set BANK_SECURE / BANK_TEST / BANK_BIND)
docker compose up -d --build
sudo bash bank-firewall.sh 8000 <admin-ip>   # open the port to the swarm nodes only
```

- Bound to the node's **private** IP only (`BANK_BIND`); never the public IP.
- `BANK_TEST=1` exposes `/test/seed` (user→token map) for the closed pentest loop —
  **not present in the real bank.**

## Pentest it (from the swarm)

```bash
# on a swarm node:
docker compose run --rm -e BANK_URL=http://<bank-private-ip>:8000 \
  -v $PWD/swarmkit:/app/swarmkit:ro worker python -m swarmkit.pentest
docker compose run --rm ... worker python -m swarmkit.pentest report
```
