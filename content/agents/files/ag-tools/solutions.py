# 1.1 Designing tools that models use well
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


# ================================================================== task 1: Build a tool definition
# Write make_tool(name, description, fields). fields is a list of [field, type, required]. Return a
# dict with "name", "description" and "input_schema", where input_schema is {"type": "object",
# "properties": {field: {"type": type}}, "required": [required fields in order],
# "additionalProperties": False}.
# Why it works: SDK helpers do exactly this from function signatures, Pydantic models or Zod
# schemas.

def make_tool(name, description, fields):
    props = {f: {"type": t} for f, t, req in fields}
    required = [f for f, t, req in fields if req]
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": props, "required": required,
                             "additionalProperties": False}}


# ================================================================== task 2: Check a call against the schema
# Write validate(schema, args) for an input_schema like the one above. Return a list of problems in
# this order: for each required field missing, "missing FIELD". For each given field not in
# properties, "unknown FIELD". For each known field with the wrong type, "FIELD must be TYPE".
# Types: string is str, integer is int (not bool), boolean is bool. Return [] if all is well.
# Why it works: Your harness should run a check like this before every tool, even with strict mode
# on.

def validate(schema, args):
    kinds = {"string": str, "integer": int, "boolean": bool}
    props = schema["properties"]
    out = ["missing " + f for f in schema["required"] if f not in args]
    out += ["unknown " + f for f in args if f not in props]
    for f, v in args.items():
        if f in props:
            t = props[f]["type"]
            ok = isinstance(v, kinds[t]) and not (t == "integer" and isinstance(v, bool))
            if not ok:
                out.append(f + " must be " + t)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build a tool definition", [('make_tool("t", "d", [["a", "string", True], ["b", "integer", False]])', {'name': 't', 'description': 'd', 'input_schema': {'type': 'object', 'properties': {'a': {'type': 'string'}, 'b': {'type': 'integer'}}, 'required': ['a'], 'additionalProperties': False}}), ('make_tool("x", "y", [])', {'name': 'x', 'description': 'y', 'input_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}})]))
    results.append(check("Task 2: Check a call against the schema", [('validate({"properties": {"a": {"type": "string"}}, "required": ["a"]}, {})', ['missing a']), ('validate({"properties": {"a": {"type": "integer"}}, "required": []}, {"a": "5", "z": 1})', ['unknown z', 'a must be integer']), ('validate({"properties": {"a": {"type": "integer"}}, "required": ["a"]}, {"a": True})', ['a must be integer']), ('validate({"properties": {"a": {"type": "boolean"}}, "required": ["a"]}, {"a": False})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
