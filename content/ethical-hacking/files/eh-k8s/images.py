# 1.2 Container and Kubernetes defence: images, Pod Security, RBAC, network policies and runtime
# Example "images" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# An admission check for images: no latest tag, pinned by digest, signed, no critical CVEs (made up images)
images = [("registry.example/shop/web@sha256:3f1a", True, 0),
          ("registry.example/shop/api:latest", True, 0),
          ("docker.io/someone/tool:1.2", False, 1),
          ("registry.example/shop/worker@sha256:9b2c", True, 3)]
for ref, signed, critical in images:
    why = []
    if ref.endswith(":latest"): why.append("uses :latest")
    if "@sha256:" not in ref: why.append("not pinned by digest")
    if not signed: why.append("not signed")
    if critical: why.append(f"{critical} critical CVE" + ("s" if critical > 1 else ""))
    print("ADMIT " if not why else "REJECT", ref.split("/")[-1], "" if not why else "(" + ", ".join(why) + ")")
