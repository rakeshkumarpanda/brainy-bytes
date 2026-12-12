# 2.2 Stateless MCP: the 2026-07-28 revision
# Example "cache" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# ttlMs: a client may reuse a tools/list result until it goes stale, instead of asking again and again.
TTL_MS = 60_000                 # the server said: fresh for 60 seconds
fetched_at = None
fetches = 0

def tools_list(now_ms):
    global fetched_at, fetches
    if fetched_at is None or now_ms - fetched_at >= TTL_MS:
        fetches += 1
        fetched_at = now_ms
        return "fetched from server"
    return "from cache, " + str((TTL_MS - (now_ms - fetched_at)) // 1000) + " s left"

for t in [0, 5_000, 30_000, 59_000, 61_000, 90_000]:
    print(str(t // 1000).rjust(3), "s:", tools_list(t))
print("server calls:", fetches, "out of 6")
