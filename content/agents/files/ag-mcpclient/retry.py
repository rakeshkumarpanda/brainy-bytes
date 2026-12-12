# 1.3 MCP clients and transports
# Example "retry" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Streamable HTTP: a broken stream loses the request. Re-send it with a new id, but the same idempotency key.
done = {}                      # idempotency key -> result, kept by the server

def server(request, drop):
    key = request["arguments"]["key"]
    if key in done:
        return done[key]       # already done: return the same result, do not renew twice
    done[key] = "renewed until 19 Dec"
    if drop:
        return None            # the work happened, but the reply was lost on the way back
    return done[key]

req_id = 1
call = {"name": "renew", "arguments": {"title": "Malgudi Days", "key": "renew-7f3a"}}
reply = server(call, drop=True)
while reply is None:
    req_id += 1                # a new JSON-RPC id for the new attempt
    print("stream broke, sending again as id", req_id)
    reply = server(call, drop=False)
print("result:", reply, "| renewals stored:", len(done))
