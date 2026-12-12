# 1.2 Building MCP servers in Python and TypeScript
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


# ================================================================== task 1: Build an input schema
# Write build_schema(params). params is a list of (name, type_name, has_default) tuples, where
# type_name is "str", "int", "float" or "bool". Return a dict with "type": "object", "properties"
# mapping each name to {"type": json_type} (string, integer, number, boolean), and "required"
# listing the names without a default, in order.
# Why it works: This is what @mcp.tool() does with your type hints.

def build_schema(params):
    names = {"str": "string", "int": "integer", "float": "number", "bool": "boolean"}
    props, required = {}, []
    for name, type_name, has_default in params:
        props[name] = {"type": names[type_name]}
        if not has_default:
            required.append(name)
    return {"type": "object", "properties": props, "required": required}


# ================================================================== task 2: Lint tool definitions
# Write lint(tool). tool is a dict with "name", "description" and "annotations" (a dict). Return a
# list of problems, in this order: "bad name" if the name is not 1 to 128 letters, digits,
# underscore or hyphen, "short description" if the description has fewer than 20 characters, and
# "unmarked delete" if the name contains "delete" but annotations has no destructiveHint set to
# True.
# Why it works: Run a linter like this in CI so every new tool is described and marked well.

import re

def lint(tool):
    problems = []
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", tool["name"]):
        problems.append("bad name")
    if len(tool["description"]) < 20:
        problems.append("short description")
    if "delete" in tool["name"] and tool["annotations"].get("destructiveHint") is not True:
        problems.append("unmarked delete")
    return problems


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build an input schema", [('build_schema([("title", "str", False), ("days", "int", True)])', {'type': 'object', 'properties': {'title': {'type': 'string'}, 'days': {'type': 'integer'}}, 'required': ['title']}), ('build_schema([])', {'type': 'object', 'properties': {}, 'required': []}), ('build_schema([("ok", "bool", False), ("x", "float", False)])["required"]', ['ok', 'x'])]))
    results.append(check("Task 2: Lint tool definitions", [('lint({"name": "book_status", "description": "Tell whether a book is on the shelf.", "annotations": {}})', []), ('lint({"name": "delete hold", "description": "Delete", "annotations": {}})', ['bad name', 'short description', 'unmarked delete']), ('lint({"name": "delete_hold", "description": "Delete a hold on a library book.", "annotations": {"destructiveHint": True}})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
