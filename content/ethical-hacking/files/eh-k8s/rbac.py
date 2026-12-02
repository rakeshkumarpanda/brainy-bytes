# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
# Example "rbac" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Look for risky RBAC grants (made up roles and bindings)
roles = {"viewer": [("get", "pods"), ("list", "pods")],
         "ci-deployer": [("*", "deployments")],
         "app-reader": [("get", "secrets"), ("list", "secrets")],
         "ops": [("*", "*")]}
bindings = [("alice", "viewer"), ("ci-bot", "ci-deployer"), ("default", "app-reader"), ("old-job", "ops")]
for subject, role in bindings:
    notes = []
    for verb, res in roles[role]:
        if verb == "*" and res == "*": notes.append("full control, like cluster-admin")
        elif verb == "*": notes.append(f"every verb on {res}")
        if res == "secrets" and verb in ("get", "list"): notes.append(f"can {verb} secrets")
    if subject == "default": notes.append("granted to the default service account")
    print(f"{subject:8} -> {role:12}", "; ".join(sorted(set(notes))) if notes else "ok")
