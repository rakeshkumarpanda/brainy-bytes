# 2.2 Mapping the customer’s systems and data
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Flag risky flows
# Write risky(flows). flows is a list of (src, dst, kind, owner) tuples. Return a list of "src ->
# dst" strings, in order, for every flow whose kind is "manual" or "ui" or whose owner is an empty
# string.
# Why it works: Each risky flow is a question for a named person in week one.

def risky(flows):
    out = []
    for src, dst, kind, owner in flows:
        if kind in ("manual", "ui") or not owner:
            out.append(f"{src} -> {dst}")
    return out


# ================================================================== task 2: Go or wait
# Write ready(access, age_hours, null_pct, sens, units_known). Score access "api" 2, "file" 1,
# anything else 0. Freshness 2 if age_hours is 24 or less, 1 if 168 or less, else 0. Quality 2 if
# null_pct is 5 or less, 1 if 20 or less, else 0. Sensitivity "public" or "internal" 2, "personal"
# 1, anything else 0. Units 2 if units_known else 0. Return "go" when the total is 7 or more and no
# score is 0, otherwise "wait".
# Why it works: A written rule means everyone on the team reads the same data the same way.

def ready(access, age_hours, null_pct, sens, units_known):
    s = [
        {"api": 2, "file": 1}.get(access, 0),
        2 if age_hours <= 24 else 1 if age_hours <= 168 else 0,
        2 if null_pct <= 5 else 1 if null_pct <= 20 else 0,
        {"public": 2, "internal": 2, "personal": 1}.get(sens, 0),
        2 if units_known else 0,
    ]
    return "go" if sum(s) >= 7 and 0 not in s else "wait"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Flag risky flows", [('risky([("A", "B", "api", "IT")])', []), ('risky([("A", "B", "manual", "IT"), ("B", "C", "api", "")])', ['A -> B', 'B -> C']), ('risky([("Portal", "Claims", "ui", "Brokers"), ("Claims", "Pay", "db", "Finance")])', ['Portal -> Claims'])]))
    results.append(check("Task 2: Go or wait", [('ready("api", 24, 3, "personal", True)', 'go'), ('ready("ui", 1, 0, "public", True)', 'wait'), ('ready("file", 100, 10, "personal", True)', 'wait'), ('ready("file", 2, 4, "internal", True)', 'go'), ('ready("api", 1, 1, "internal", False)', 'wait')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
