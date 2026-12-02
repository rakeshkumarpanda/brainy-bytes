# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
# Example "netpol" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# With a default deny NetworkPolicy, only listed flows are allowed (made up app)
allowed = {("ingress", "web"), ("web", "api"), ("api", "db")}
attempts = [("ingress", "web"), ("web", "api"), ("api", "db"), ("web", "db"), ("db", "internet"), ("api", "metadata")]
for src, dst in attempts:
    ok = (src, dst) in allowed
    print(f"{src:8} -> {dst:9}", "allowed" if ok else "DENIED by default deny")
print("A pod taken over in 'web' can no longer reach the database or the internet directly.")
