"""Nemo Claw worker agent.

A lightweight, I/O-bound agent. Many of these run per container; many containers
run per node; both nodes share one bus -> "1000 logical agents" as the GPU
inference backend (attached tomorrow) becomes the only real bottleneck.

Each agent:
  1. pulls candidate tasks from the shared backlog,
  2. checks shared knowledge (skip if already tested anywhere in the swarm),
  3. atomically claims a task (dedup: exactly one agent per task swarm-wide),
  4. asks the model router for a plan (worker tier),
  5. performs the sanctioned, in-scope action ONLY via the egress guardrail,
  6. records the finding and publishes it for peer review.

It also makes one deliberately out-of-scope request to demonstrate that the
guardrail blocks it. It never generates fuzzing/DoS traffic.
"""
import os
import time
import socket

import requests

from .bus import Bus

WID = os.environ.get("WORKER_ID") or f"w-{socket.gethostname()}"
NODE = os.environ.get("NODE_NAME", "node")
ROUTER = os.environ.get("ROUTER_URL", "http://router:9000")
GUARD = os.environ.get("GUARDRAIL_URL", "http://guardrail:8080")
PROBE = os.environ.get("PROBE_URL", "https://api.ipify.org?format=json")
ROLE = os.environ.get("ROLE", "worker")  # "reviewer" for the single metered-model agent


def think(prompt, tier="worker"):
    try:
        return requests.post(f"{ROUTER}/v1/route",
                             json={"tier": tier, "prompt": prompt}, timeout=30).json()
    except Exception as e:
        return {"ok": False, "error": str(e)}


def egress(url):
    try:
        return requests.post(f"{GUARD}/egress",
                             json={"url": url, "worker": WID}, timeout=30).json()
    except Exception as e:
        return {"ok": False, "error": str(e)}


def work_once(bus):
    did = False
    for t in bus.backlog():
        if bus.is_tested(t):
            continue
        if not bus.claim(t, WID):
            bus.event("dedup_skip", worker=WID, task=t, owner=bus.owner(t))
            continue
        tier = "reviewer" if ROLE == "reviewer" else "worker"
        decision = think(f"Plan a safe, in-scope verification for {t}", tier=tier)
        probe = egress(PROBE)  # sanctioned recon through guardrail + rotating proxy
        bus.record(t, {
            "task": t, "worker": WID, "node": NODE, "role": ROLE,
            "model": decision.get("provider"),
            "decision": decision.get("response"),
            "egress": probe, "ts": time.time(),
        })
        bus.publish("collab", {"task": t, "worker": WID, "node": NODE,
                               "exit_ip": probe.get("exit_ip")})
        bus.event("task_done", worker=WID, task=t, exit_ip=str(probe.get("exit_ip")))
        did = True
        time.sleep(0.5)
    return did


def run():
    bus = Bus()
    # tolerate redis not being ready yet at first boot
    for _ in range(30):
        try:
            bus.ping()
            break
        except Exception:
            time.sleep(2)
    bus.event("worker_up", worker=WID, role=ROLE)

    demoed = False
    idle = 0
    while True:
        try:
            did = work_once(bus)
            if not demoed:
                # prove the guardrail blocks an out-of-scope target
                b = egress("https://example.org/admin")
                bus.event("demo_block_attempt", worker=WID, blocked=bool(b.get("blocked")))
                demoed = True
            if did:
                idle = 0
            else:
                idle += 1
                if idle % 12 == 0:
                    bus.event("worker_idle", worker=WID)
                time.sleep(5)
        except Exception as e:
            bus.event("worker_error", worker=WID, err=str(e)[:200])
            time.sleep(3)


if __name__ == "__main__":
    run()
