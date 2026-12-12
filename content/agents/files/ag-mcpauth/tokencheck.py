# 2.1 MCP authorization and security
# Example "tokencheck" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# What an MCP server checks on every request before it runs any tool.
import time

ME = "https://mcp.library.example/mcp"
TRUSTED_ISSUER = "https://auth.library.example"

def check(token, needed_scope):
    if token["iss"] != TRUSTED_ISSUER:
        return "401 wrong issuer"
    if token["aud"] != ME:
        return "401 token was made for another server"
    if token["exp"] < time.time():
        return "401 expired, use the refresh token"
    if needed_scope not in token["scope"].split():
        return "403 insufficient_scope, ask the user for " + needed_scope
    return "200 ok"

now = time.time()
good = {"iss": TRUSTED_ISSUER, "aud": ME, "exp": now + 600, "scope": "books:read"}
print(check(good, "books:read"))
print(check(good, "books:renew"))
print(check({**good, "aud": "https://mail.example/api"}, "books:read"))
print(check({**good, "exp": now - 5}, "books:read"))
