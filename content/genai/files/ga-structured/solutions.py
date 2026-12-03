# 2.2 Structured output: JSON, schemas, Pydantic and Zod
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Validate against a small schema
# Write validate(obj, schema). schema maps a field name to [type_name, required], where type_name is
# "str", "int" or "list". Return a sorted list of messages: "missing X" for a required field that is
# absent, "type X" when a present field has the wrong type, and "extra X" for fields not in the
# schema. Treat True and False as not int.
# Why it works: This is a mini version of what Pydantic does on every reply.

def validate(obj, schema):
    types = {"str": str, "int": int, "list": list}
    out = []
    for field, (tname, required) in schema.items():
        if field not in obj:
            if required:
                out.append("missing " + field)
            continue
        v = obj[field]
        ok = isinstance(v, types[tname]) and not (tname == "int" and isinstance(v, bool))
        if not ok:
            out.append("type " + field)
    out += ["extra " + f for f in obj if f not in schema]
    return sorted(out)


# ================================================================== task 2: Pull JSON out of a chatty reply
# Write pull_json(text). Take the text from the first “{“ to the last “}”, parse it with json.loads
# and return the result. Return None if there are no braces or the JSON is invalid.
# Why it works: A common helper when a model has no strict JSON mode.

import json

def pull_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Validate against a small schema", [('validate({"name": "Asha", "age": 12}, {"name": ["str", True], "age": ["int", True]})', []), ('validate({"age": "12"}, {"name": ["str", True], "age": ["int", True]})', ['missing name', 'type age']), ('validate({"name": "Mo", "x": 1, "tags": "a"}, {"name": ["str", True], "tags": ["list", False]})', ['extra x', 'type tags']), ('validate({"name": "A", "age": True}, {"name": ["str", True], "age": ["int", True]})', ['type age'])]))
    results.append(check("Task 2: Pull JSON out of a chatty reply", [('pull_json("Here you go: {\\"a\\": 1} thanks")', {'a': 1}), ('pull_json("{\\"a\\": 1,}")', None), ('pull_json("no json here")', None), ('pull_json("x {\\"b\\": {\\"c\\": [1, 2]}} y")', {'b': {'c': [1, 2]}})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
