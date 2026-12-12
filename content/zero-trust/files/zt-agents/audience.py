# 3.1 Identity for AI agents: delegation, MCP authorization and guardrails
# Example "audience" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What an MCP server checks before it runs any tool
import time

ME = "https://mcp.school.example"          # this server's canonical URI
NOW = int(time.time())

tokens = [
    {"aud": ME, "scope": "calendar:read", "exp": NOW + 600},
    {"aud": "https://mail.school.example", "scope": "mail:send", "exp": NOW + 600},
    {"aud": ME, "scope": "calendar:read", "exp": NOW - 5},
]
for t in tokens:
    if t["aud"] != ME:
        print("401: token was made for", t["aud"])
    elif t["exp"] < NOW:
        print("401: token expired")
    elif "calendar:read" not in t["scope"].split():
        print("403: insufficient_scope")
    else:
        print("200: run the tool")
