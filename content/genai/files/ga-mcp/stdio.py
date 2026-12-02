# 2.1 The Model Context Protocol (MCP)
# Example "stdio" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# The stdio transport: one JSON message per line on the server's stdin and stdout
import json

stdout = []                                  # what the server writes
def send(msg):
    stdout.append(json.dumps(msg) + "\n")    # newline separated, no newlines inside a message

send({"jsonrpc": "2.0", "id": 1, "result": {"tools": []}})
stdout.append("Loading weather data...\n")    # a stray print to stdout: a common bug
send({"jsonrpc": "2.0", "id": 2, "result": {"content": []}})

for line in "".join(stdout).splitlines():    # what the client reads
    try:
        print("ok   ", json.loads(line)["id"])
    except json.JSONDecodeError:
        print("BAD  ", repr(line), "is not JSON. Log to stderr instead.")
