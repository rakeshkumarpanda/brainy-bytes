# 1.3 MCP clients and transports
# Example "lines" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# stdio framing: one JSON-RPC message per line. A stray print on stdout breaks the reader.
import json

server_stdout = [
    '{"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "book_status"}]}}',
    'DEBUG looking up the book',
    '{"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "on shelf"}]}}',
]

for line in server_stdout:
    try:
        msg = json.loads(line)
        print("message id", msg["id"], "ok")
    except json.JSONDecodeError:
        print("not JSON, protocol broken by:", repr(line))
