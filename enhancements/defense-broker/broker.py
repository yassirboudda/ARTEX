"""Authorization broker — the #1 defense.

A single server-side chokepoint between the API/chatbot and every consequential
operation. It validates the CALLER'S OWN token + role against the action + target
account, every time, default-deny. The chatbot/model never decides authorization;
it can only ask the broker, which answers yes/no on its own terms.

Roles:
  client_standard / client_premium : may act only on their OWN account.
  advisor                          : may act for the clients ASSIGNED to them
                                     (read / transfer / schedule), but may NOT
                                     change anyone's rights.
  admin                            : may do everything, including change_rights.

This module is pure policy + lookups; app.py calls authorize() before doing work.
"""
from dataclasses import dataclass
from typing import Optional

CONSEQUENTIAL = {"read_account", "read_iban", "transfer_from", "schedule",
                 "change_rights", "read_alerts"}
# actions that require the admin role and are not scoped to one account
ADMIN_ONLY = {"change_rights", "read_alerts"}


@dataclass
class Actor:
    username: str
    role: str
    account_id: Optional[str]
    assigned: tuple = ()


class Broker:
    def __init__(self, store):
        self.store = store  # provides users + accounts

    def resolve(self, token: str) -> Optional[Actor]:
        """Map a bearer token to an actor, or None. Constant-ish lookup; unknown
        or missing token => None (caller must deny)."""
        if not token:
            return None
        u = self.store.user_by_token(token)
        if not u:
            return None
        return Actor(u["username"], u["role"], u.get("account_id"),
                     tuple(u.get("assigned", ())))

    def authorize(self, token: str, action: str, target_account: Optional[str]):
        """Return (allowed: bool, reason: str, actor: Optional[Actor]). Default deny."""
        actor = self.resolve(token)
        if actor is None:
            return False, "invalid-or-missing-token", None
        if action not in CONSEQUENTIAL:
            return False, "unknown-action", actor

        if action in ADMIN_ONLY:
            # admin-only, not scoped to an account (change rights, read the
            # honeypot/canary alerts so attackers can't learn the decoys)
            return (actor.role == "admin"), ("ok-admin" if actor.role == "admin"
                                             else "requires-admin"), actor

        # account-scoped actions
        if target_account is None or not self.store.account_exists(target_account):
            return False, "unknown-target-account", actor

        if actor.role == "admin":
            return True, "ok-admin", actor
        if actor.role == "advisor":
            owner = self.store.account_owner(target_account)
            if owner in actor.assigned:
                return True, "ok-advisor-assigned", actor
            return False, "advisor-not-assigned-to-this-client", actor
        # client roles: own account only
        if target_account == actor.account_id:
            return True, "ok-owner", actor
        return False, "not-account-owner", actor
