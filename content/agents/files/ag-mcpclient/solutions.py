# 1.3 MCP clients and transports
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Split a stream into messages
# Write split_lines(buffer, chunk). Add chunk to buffer, then cut off every complete line (ending in
# a newline). Return a tuple: the list of complete lines without the newline and skipping empty
# ones, and the text left in the buffer.
# Why it works: This is the heart of every stdio reader.

def split_lines(buffer, chunk):
    buffer += chunk
    lines = []
    while "\n" in buffer:
        line, buffer = buffer.split("\n", 1)
        if line.strip():
            lines.append(line)
    return (lines, buffer)


# ================================================================== task 2: Pick the transport
# Write transport(cfg). cfg is a server entry from a host config. Return "stdio" if it has a
# "command" key, "http" if it has a "url" starting with "https://", "http" if the url starts with
# "http://localhost", "insecure" for any other "http://" url, and "unknown" otherwise.
# Why it works: Hosts refuse plain http to remote servers, because tokens would travel unencrypted.

def transport(cfg):
    if "command" in cfg:
        return "stdio"
    url = cfg.get("url", "")
    if url.startswith("https://") or url.startswith("http://localhost"):
        return "http"
    if url.startswith("http://"):
        return "insecure"
    return "unknown"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Split a stream into messages", [('split_lines("", \'{"id":1}\\n{"id"\')', (['{"id":1}'], '{"id"')), ('split_lines(\'{"id"\', \':2}\\n\\n\')', (['{"id":2}'], '')), ('split_lines("", "abc")', ([], 'abc'))]))
    results.append(check("Task 2: Pick the transport", [('transport({"command": "python", "args": ["server.py"]})', 'stdio'), ('transport({"url": "https://mcp.example.com/mcp"})', 'http'), ('transport({"url": "http://localhost:8000/mcp"})', 'http'), ('transport({"url": "http://shop.example/mcp"})', 'insecure'), ('transport({})', 'unknown')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
