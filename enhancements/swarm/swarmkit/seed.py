"""Seed the shared backlog with tasks (idempotent). Run once per deployment."""
from .bus import Bus

TASKS = [f"recon-check-{i:03d}" for i in range(1, 31)]

if __name__ == "__main__":
    b = Bus()
    b.seed_tasks(TASKS)
    print(f"seeded {len(TASKS)} tasks; backlog now holds {len(b.backlog())}")
