"""Blue-team SOC monitor.

Tails the swarm's audit stream + alert channel and flags anomalies. The key
defensive behaviour tonight: if a single worker keeps hitting the egress
guardrail (out-of-scope / fuzz), that worker is treated as a possible
honeypot-tripped "zombie" and flagged for kill + respawn — which is cheap because
every worker is a throwaway, isolated container.
"""
import time
import collections

from .bus import Bus

ZOMBIE_THRESHOLD = 5

bus = Bus()


def run():
    for _ in range(30):
        try:
            bus.ping()
            break
        except Exception:
            time.sleep(2)
    bus.event("soc_up")
    print("[SOC] blue-team monitor online", flush=True)

    last = "$"  # only new events
    blocks = collections.Counter()
    flagged = set()
    ps = bus.pubsub("alerts")

    while True:
        try:
            streams = bus.r.xread({"events": last}, block=2000, count=100)
        except Exception as e:
            print(f"[SOC] bus error: {e}", flush=True)
            time.sleep(2)
            continue

        for _name, entries in streams or []:
            for eid, f in entries:
                last = eid
                kind = f.get("kind")
                if kind == "guardrail_block":
                    w = f.get("worker", "?")
                    blocks[w] += 1
                    print(f"[SOC][ALERT] guardrail block by {w}: "
                          f"{f.get('reason')} host={f.get('host')}", flush=True)
                    if blocks[w] >= ZOMBIE_THRESHOLD and w not in flagged:
                        flagged.add(w)
                        print(f"[SOC][ESCALATE] worker {w} repeatedly tripping the "
                              f"guardrail -> possible zombie. Recommend: "
                              f"docker kill + respawn (isolated container).", flush=True)
                elif kind == "router_budget_block":
                    print("[SOC][ALERT] reviewer model budget exhausted — "
                          "throttling scarce provider", flush=True)
                elif kind == "worker_error":
                    print(f"[SOC][WARN] worker {f.get('worker')} error: "
                          f"{f.get('err')}", flush=True)

        msg = ps.get_message(timeout=0.1)
        while msg:
            print(f"[SOC][LIVE] {msg.get('data')}", flush=True)
            msg = ps.get_message(timeout=0.1)


if __name__ == "__main__":
    run()
