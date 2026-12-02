# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
# Example "podcheck" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Check pod settings against the restricted Pod Security Standard (made up pods, simplified)
pods = {"web":    {"privileged": False, "runAsNonRoot": True,  "allowPrivilegeEscalation": False, "drop": ["ALL"], "hostPath": False},
        "legacy": {"privileged": False, "runAsNonRoot": False, "allowPrivilegeEscalation": True,  "drop": [],      "hostPath": False},
        "debug":  {"privileged": True,  "runAsNonRoot": False, "allowPrivilegeEscalation": True,  "drop": [],      "hostPath": True}}
for name, s in pods.items():
    fails = []
    if s["privileged"]: fails.append("privileged")
    if s["hostPath"]: fails.append("hostPath volume")
    if not s["runAsNonRoot"]: fails.append("may run as root")
    if s["allowPrivilegeEscalation"]: fails.append("privilege escalation allowed")
    if "ALL" not in s["drop"]: fails.append("capabilities not dropped")
    print(f"{name:7}", "meets restricted" if not fails else "fails: " + ", ".join(fails))
