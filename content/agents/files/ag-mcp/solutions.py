# 1.1 MCP: one standard plug for tools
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


# ================================================================== task 1: Count the connectors
# Write saving(apps, tools) that returns a tuple: the number of custom connectors without a standard
# (apps times tools), the number of MCP pieces (apps plus tools), and how many are saved.
# Why it works: Standards pay off as the number of apps and tools grows.

def saving(apps, tools):
    custom = apps * tools
    pieces = apps + tools
    return (custom, pieces, custom - pieces)


# ================================================================== task 2: Route JSON-RPC methods
# Write route(msg, tools). msg is a dict with "id", "method" and maybe "params". tools maps names to
# functions taking one dict. For "tools/list" return {"id": id, "result": sorted tool names}. For
# "tools/call" run the tool with params["arguments"] and return {"id": id, "result": value}. If the
# tool name is unknown return {"id": id, "error": -32602}. Any other method returns {"id": id,
# "error": -32601}.
# Why it works: Every MCP SDK has a router like this at its heart.

def route(msg, tools):
    i = msg["id"]
    if msg["method"] == "tools/list":
        return {"id": i, "result": sorted(tools)}
    if msg["method"] == "tools/call":
        name = msg["params"]["name"]
        if name not in tools:
            return {"id": i, "error": -32602}
        return {"id": i, "result": tools[name](msg["params"]["arguments"])}
    return {"id": i, "error": -32601}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count the connectors", [('saving(3, 5)', (15, 8, 7)), ('saving(1, 1)', (1, 2, -1)), ('saving(6, 10)', (60, 16, 44))]))
    results.append(check("Task 2: Route JSON-RPC methods", [('route({"id": 1, "method": "tools/list"}, {"b": len, "a": len})', {'id': 1, 'result': ['a', 'b']}), ('route({"id": 2, "method": "tools/call", "params": {"name": "n", "arguments": {"x": 1}}}, {"n": len})', {'id': 2, 'result': 1}), ('route({"id": 3, "method": "tools/call", "params": {"name": "zz", "arguments": {}}}, {"n": len})', {'id': 3, 'error': -32602}), ('route({"id": 4, "method": "ping"}, {})', {'id': 4, 'error': -32601})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
