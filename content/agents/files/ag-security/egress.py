# 2.2 Securing agents
# Example "egress" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# An egress allowlist: the agent may only send requests to hosts you approved in advance.
from urllib.parse import urlparse

ALLOWED = {"api.railway.example", "api.hotels.example"}

def may_send(url):
    host = urlparse(url).hostname or ""
    return host in ALLOWED

for url in ["https://api.railway.example/search?to=Jaipur",
            "https://api.hotels.example/book",
            "https://unknown-site.example/collect?data=contacts",
            "https://api.railway.example.evil.example/x"]:
    print("ALLOW" if may_send(url) else "BLOCK", url)
