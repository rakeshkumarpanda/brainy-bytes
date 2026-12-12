# 2.2 Letting agents run code safely: sandboxes
# Example "allow" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Layer 4: an outgoing network allowlist. Everything not listed is blocked and logged.
from urllib.parse import urlparse

ALLOW = {"pypi.org", "files.pythonhosted.org", "api.example-weather.in"}
log = []

def fetch(url):
    host = urlparse(url).hostname or ""
    if host not in ALLOW:
        log.append(("blocked", host))
        return f"blocked: {host} is not on the allowlist"
    return f"ok: fetched {url}"

for u in ("https://pypi.org/simple/numpy/", "https://unknown-upload.example/drop", "http://169.254.169.254/latest"):
    print(fetch(u))
print("log:", log)
