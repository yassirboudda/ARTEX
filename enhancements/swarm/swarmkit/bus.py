"""Shared knowledge / coordination bus for the swarm (Redis-backed).

This is the single mechanism that makes the swarm *collaborate* instead of
duplicating work:

* claim()      -> atomic, swarm-wide task lock (dedup: exactly one agent per task,
                  across BOTH nodes, because they share one Redis).
* is_tested()  -> shared knowledge set: once any agent has tested something, every
                  other agent on either node sees it and skips it.
* record()     -> store a finding so peers can build on it (peer review).
* event()      -> append to an audit stream the SOC/blue-team tails.
* publish()/pubsub() -> live collaboration channel.
"""
import os
import time
import json
import redis


def _client():
    return redis.Redis(
        host=os.environ.get("REDIS_HOST", "redis"),
        port=int(os.environ.get("REDIS_PORT", "6379")),
        password=os.environ.get("REDIS_PASSWORD") or None,
        decode_responses=True,
        socket_timeout=5,
        socket_connect_timeout=5,
        health_check_interval=30,
    )


class Bus:
    def __init__(self):
        self.r = _client()
        self.node = os.environ.get("NODE_NAME", "node")

    # ---- dedup / claims -------------------------------------------------
    def claim(self, task_id, worker):
        """Atomically claim a task. Returns True only for the one winner."""
        return bool(self.r.set(f"claim:{task_id}", worker, nx=True, ex=3600))

    def owner(self, task_id):
        return self.r.get(f"claim:{task_id}")

    # ---- shared knowledge ----------------------------------------------
    def record(self, task_id, data):
        self.r.set(f"result:{task_id}", json.dumps(data))
        self.r.sadd("tested", task_id)

    def result(self, task_id):
        v = self.r.get(f"result:{task_id}")
        return json.loads(v) if v else None

    def is_tested(self, task_id):
        return self.r.sismember("tested", task_id)

    def seed_tasks(self, tasks):
        if tasks:
            self.r.sadd("backlog", *tasks)

    def backlog(self):
        return sorted(self.r.smembers("backlog"))

    # ---- audit stream (SOC tails this) ---------------------------------
    def event(self, kind, **fields):
        fields.update(kind=kind, node=self.node, ts=f"{time.time():.3f}")
        self.r.xadd("events", {k: str(v) for k, v in fields.items()},
                    maxlen=10000, approximate=True)

    # ---- live collaboration --------------------------------------------
    def publish(self, channel, msg):
        self.r.publish(channel, json.dumps(msg))

    def pubsub(self, *channels):
        ps = self.r.pubsub(ignore_subscribe_messages=True)
        ps.subscribe(*channels)
        return ps

    def ping(self):
        return self.r.ping()
