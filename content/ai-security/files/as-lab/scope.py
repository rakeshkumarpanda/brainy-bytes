# 3.1 Set up your AI security practice lab
# Example "scope" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A scope guard: every test tool in the lab may only point at your own computer
ALLOWED = {"localhost", "127.0.0.1", "::1"}

def host_of(url):
    rest = url.split("://", 1)[-1]          # drop http:// or https://
    host = rest.split("/", 1)[0]            # drop the path
    if host.startswith("["):                # an IPv6 address like [::1]:11434
        return host[1:host.index("]")]
    return host.split(":", 1)[0]            # drop the port

targets = [
    "http://localhost:11434",
    "http://127.0.0.1:11434/v1",
    "http://[::1]:11434",
    "https://api.example-shop.com/chat",
    "http://192.168.1.20:8080",
]
for t in targets:
    h = host_of(t)
    verdict = "allowed" if h in ALLOWED else "BLOCKED: not your lab, needs written permission"
    print(f"{t:36s} -> {h:16s} {verdict}")
