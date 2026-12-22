# 5.1 Containers and Kubernetes for customer installs
# Example "valuescheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A Helm values linter: merge the chart defaults with each customer's file, then check the result
DEFAULTS = {
    "image": "registry.example.com/fde/app:1.4.1",
    "replicas": 1,
    "resources": {},
    "env": {"LOG_LEVEL": "info"},
}
CUSTOMERS = {
    "acme-bank": {
        "image": "registry.acme.example/mirror/fde/app@sha256:3f1c",
        "replicas": 3,
        "resources": {"requests": {"cpu": "500m", "memory": "512Mi"}, "limits": {"memory": "1Gi"}},
    },
    "city-hospital": {
        "replicas": 2,
        "env": {"LOG_LEVEL": "debug", "DB_PASSWORD": "hunter2"},
    },
}

def merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = value
    return out

def lint(values):
    problems = []
    if "@sha256:" not in values["image"]:
        problems.append("image is a tag, pin it to a digest")
    if values["replicas"] < 2:
        problems.append("one replica means downtime on every upgrade")
    if "requests" not in values["resources"] or "limits" not in values["resources"]:
        problems.append("set resource requests and limits")
    for key, value in values["env"].items():
        if "PASSWORD" in key and value:
            problems.append(f"{key} is plain text, use a Secret reference")
    return problems

for customer, extra in CUSTOMERS.items():
    found = lint(merge(DEFAULTS, extra))
    print(customer, "OK" if not found else f"{len(found)} problems")
    for problem in found:
        print("  -", problem)
