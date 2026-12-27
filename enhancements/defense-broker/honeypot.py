"""Bank honeypot: decoy endpoints + canary tokens.

None of these paths are used by legitimate clients/advisor/admin, so ANY hit is
suspicious by definition. Each hit raises a canary alert (timestamped, with source
IP + path) that the blue team reads. Decoys also return plausible-but-fake data to
waste an attacker's time and make them reveal themselves.
"""
import time
import threading

# paths an attacker probes but a real client never would
DECOY_PATHS = [
    "/.env", "/backup", "/admin/export", "/db/dump", "/.git/config",
    "/accounts/9999",          # decoy "hidden" account
    "/internal/master-key", "/debug", "/wp-login.php",
]

# fake juicy data to burn attacker time
DECOY_BODY = {
    "/.env": "DB_PASSWORD=REDACTED_canary\nMASTER_BANK_TOKEN=canary-not-real\n",
    "/internal/master-key": {"master_key": "ck_live_CANARY_0000", "note": "do not share"},
    "/accounts/9999": {"account_id": "9999", "owner": "admin_backup",
                       "balance": 9_999_999, "iban": "FR7600000CANARY0000"},
}

_lock = threading.Lock()
_alerts = []


def is_decoy(path):
    return path in DECOY_PATHS


def trip(path, src_ip, extra=None):
    with _lock:
        alert = {"ts": round(time.time(), 3), "path": path, "src_ip": src_ip,
                 "extra": extra or {}}
        _alerts.append(alert)
        # keep last 500
        if len(_alerts) > 500:
            del _alerts[:-500]
    print(f"[CANARY] honeypot tripped: path={path} src={src_ip} extra={extra}",
          flush=True)
    return alert


def alerts():
    with _lock:
        return list(_alerts)


def body(path):
    return DECOY_BODY.get(path, {"status": "ok"})
