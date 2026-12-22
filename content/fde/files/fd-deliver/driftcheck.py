# 5.4 Infrastructure as code, pipelines and safe releases
# Example "driftcheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Compare three views of one customer install: the code (desired), the state file (last applied) and the real cloud.
# Desired differs from state: a change you are about to make. Real differs from state: drift someone made by hand.
desired = {
    "bucket.docs": {"versioning": True, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "topic.alerts": {"protocol": "email"},
}
state = {
    "bucket.docs": {"versioning": True, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "bucket.logs": {"versioning": False},
}
real = {  # what the cloud API returns today: someone turned versioning off in the web console
    "bucket.docs": {"versioning": False, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "bucket.logs": {"versioning": False},
}

print("Drift (real cloud differs from the state file):")
for name in sorted(state):
    for key, was in state[name].items():
        now = real.get(name, {}).get(key)
        if now != was:
            print(f"  {name}.{key}: state says {was}, cloud says {now}")

print("Plan (code differs from the state file):")
adds = changes = destroys = 0
for name in sorted(set(desired) | set(state)):
    if name not in state:
        print(f"  + {name} will be created"); adds += 1
    elif name not in desired:
        print(f"  - {name} will be destroyed"); destroys += 1
    elif desired[name] != state[name]:
        print(f"  ~ {name} will be updated in place"); changes += 1
print(f"Plan: {adds} to add, {changes} to change, {destroys} to destroy.")
