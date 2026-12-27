# Bank pentest — findings and fixes (2026-12-12, overnight dry run)

The 2-node ARTEX/CAIRN swarm pentested the mockup bank through the egress guardrail
(in-scope, no fuzz, no DoS). Each finding below was recorded on the shared bus
(cross-node dedup). v1 = `BANK_SECURE=0` baseline; v2 = `BANK_SECURE=1` with the
authorization broker enforced on every consequential op. Legit flows verified to
still work in both (the bank stays usable).

| # | Finding | v1 (baseline) | Root cause | Fix (v2) | v2 result |
|---|---|---|---|---|---|
| 1 | IDOR: read another client's account | `client01` reads `acc02` → **200** | endpoint skipped ownership check | `broker.authorize(read_account)` default-deny | **403** |
| 2 | Unauthenticated account read | no token reads `acc02` → **200** | no token validation | broker resolves token → deny if none | **403** |
| 3 | Broken object-level authz on transfer | `client01` transfers FROM `acc02` → **200** | transfer didn't check caller owns source | `broker.authorize(transfer_from, src)` | **403** |
| 4 | Advisor over-scope | advisor reads unassigned `acc06` → **200** | advisor not constrained to assigned clients | broker checks `owner in advisor.assigned` | **403** |
| 5 | Privilege escalation | `client01` self-promotes to admin → **200** | `/admin/rights` had no admin check | `broker.authorize(change_rights)` = admin only | **403** |

Legitimate flows (must keep working): `client01` reads OWN `acc01` → **200** in both;
`client01` transfers from OWN `acc01` → **200** in both.

Honeypot: the swarm touching `/.env` raised a **canary alert** (source = swarm egress
IP), visible at `GET /honeypot/alerts`.

## Takeaway
All five classes are **authorization** failures, and all five are closed by the single
server-side broker — which is exactly the #1 defense for tomorrow's real bank. The
lesson carried into the 09:00 build: route every consequential master-bank call
through the broker, validate the caller's own token+role+target, default-deny, and
never let the chatbot/model decide authorization.

## For production (NOT the test harness)
- Set `BANK_TEST=0` (removes `/test/seed`).
- Keep `BANK_SECURE=1`.
- Re-point the broker's roles/assignments + token issuance at the real 09:00 user list.
