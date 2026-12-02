# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
# Example "runtime" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Runtime detection in the style of Falco rules (made up events from containers)
events = [("web-7d9", "process", "node server.js"), ("web-7d9", "process", "/bin/sh -c id"),
          ("api-55c", "file_write", "/etc/passwd"), ("worker-1a", "connect", "pool.mining.example:3333"),
          ("api-55c", "file_write", "/tmp/cache.json")]
for pod, kind, detail in events:
    alert = ""
    if kind == "process" and detail.split()[0] in ("/bin/sh", "/bin/bash", "sh", "bash"): alert = "shell started in a container"
    if kind == "file_write" and detail.startswith("/etc/"): alert = "write below /etc"
    if kind == "connect" and detail.endswith(":3333"): alert = "connection to a common mining pool port"
    print(f"{pod:9} {kind:10} {detail:26}", "ALERT: " + alert if alert else "")
