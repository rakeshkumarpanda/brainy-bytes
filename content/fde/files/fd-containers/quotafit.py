# 5.1 Containers and Kubernetes for customer installs
# Example "quotafit" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Will my install fit the namespace quota the platform team gave me? Count the rollout surge too
QUOTA = {"cpu": 4.0, "memory_gi": 8.0, "pods": 10, "gpu": 1}
PLAN = [
    # name, replicas, cpu each, memory Gi each, gpu each, surge pods during an upgrade
    ("web", 3, 0.5, 0.5, 0, 1),
    ("worker", 2, 0.5, 1.0, 0, 1),
    ("model", 1, 1.0, 4.0, 1, 0),
]

def need(plan, with_surge):
    total = {"cpu": 0.0, "memory_gi": 0.0, "pods": 0, "gpu": 0}
    for name, n, cpu, mem, gpu, surge in plan:
        count = n + (surge if with_surge else 0)
        total["cpu"] += count * cpu
        total["memory_gi"] += count * mem
        total["pods"] += count
        total["gpu"] += count * gpu
    return total

for label, surge in (("steady state", False), ("during a rolling upgrade", True)):
    total = need(PLAN, surge)
    over = [k for k in QUOTA if total[k] > QUOTA[k]]
    print(f"{label}: " + ", ".join(f"{k} {total[k]:g}/{QUOTA[k]:g}" for k in QUOTA))
    print("  fits" if not over else f"  over quota on {', '.join(over)}: the new pods stay Pending")
