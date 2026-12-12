# 2.1 Structured output: exact shapes you can trust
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


# ================================================================== task 1: Validate a booking
# Write check_booking(d) for a dict d. Return a list of problems in this order: "name missing" if no
# non empty string name, "seats 1 to 6" unless seats is an int (not bool) from 1 to 6, "class SL, 3A
# or 2A" unless class is one of those, then "extra FIELD" for each other key in d, in order. Return
# [] if valid.
# Why it works: This is the check you keep even when the API enforces the shape.

def check_booking(d):
    out = []
    name = d.get("name")
    if not (isinstance(name, str) and name.strip()):
        out.append("name missing")
    s = d.get("seats")
    if not (type(s) is int and 1 <= s <= 6):
        out.append("seats 1 to 6")
    if d.get("class") not in ("SL", "3A", "2A"):
        out.append("class SL, 3A or 2A")
    out += ["extra " + k for k in d if k not in ("name", "seats", "class")]
    return out


# ================================================================== task 2: A repair loop
# Write repair(attempts, check, max_tries). attempts is a list of dicts the model would give, in
# order. check(d) returns a list of errors. Go through at most max_tries attempts. Return
# [tries_used, d] for the first valid one, or [tries_used, None] if none was valid.
# Why it works: A short, capped repair loop is standard in every agent that writes data.

def repair(attempts, check, max_tries):
    tries = 0
    for d in attempts[:max_tries]:
        tries += 1
        if not check(d):
            return [tries, d]
    return [tries, None]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Validate a booking", [('check_booking({"name": "Asha", "seats": 2, "class": "3A"})', []), ('check_booking({"seats": "2", "class": "1A"})', ['name missing', 'seats 1 to 6', 'class SL, 3A or 2A']), ('check_booking({"name": "A", "seats": True, "class": "SL", "vip": 1})', ['seats 1 to 6', 'extra vip'])]))
    results.append(check("Task 2: A repair loop", [('repair([{"a": 1}, {"a": 2}], lambda d: [] if d["a"] == 2 else ["bad"], 3)', [2, {'a': 2}]), ('repair([{"a": 1}, {"a": 1}, {"a": 2}], lambda d: [] if d["a"] == 2 else ["bad"], 2)', [2, None]), ('repair([], lambda d: [], 3)', [0, None])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
