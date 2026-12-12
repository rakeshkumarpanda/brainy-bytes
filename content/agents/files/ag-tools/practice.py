# 1.1 Designing tools that models use well
# Practice tasks. Fill in each function, then run this file.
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
# Hint: Build properties with a dict comprehension and required with a list comprehension.

def make_tool(name, description, fields):
    # your code here
    pass


# ================================================================== task 2: Check a call against the schema
# Write validate(schema, args) for an input_schema like the one above. Return a list of problems in
# this order: for each required field missing, "missing FIELD". For each given field not in
# properties, "unknown FIELD". For each known field with the wrong type, "FIELD must be TYPE".
# Types: string is str, integer is int (not bool), boolean is bool. Return [] if all is well.
# Hint: In Python True is an int, so check bool separately for integer fields.

def validate(schema, args):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Build a tool definition", [('make_tool("t", "d", [["a", "string", True], ["b", "integer", False]])', {'name': 't', 'description': 'd', 'input_schema': {'type': 'object', 'properties': {'a': {'type': 'string'}, 'b': {'type': 'integer'}}, 'required': ['a'], 'additionalProperties': False}}), ('make_tool("x", "y", [])', {'name': 'x', 'description': 'y', 'input_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}})]))
    results.append(check("Task 2: Check a call against the schema", [('validate({"properties": {"a": {"type": "string"}}, "required": ["a"]}, {})', ['missing a']), ('validate({"properties": {"a": {"type": "integer"}}, "required": []}, {"a": "5", "z": 1})', ['unknown z', 'a must be integer']), ('validate({"properties": {"a": {"type": "integer"}}, "required": ["a"]}, {"a": True})', ['a must be integer']), ('validate({"properties": {"a": {"type": "boolean"}}, "required": ["a"]}, {"a": False})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
