# 2.2 The secure AI lifecycle: from design to retirement
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: First failing gate
# Write first_failure(pipeline). pipeline is a list of (stage, checks) where checks maps check names
# to True or False. Return the first stage with a failing check, or None if all pass.
# Why it works: Stop the pipeline there.

def first_failure(pipeline):
    for stage, checks in pipeline:
        if not all(checks.values()):
            return stage
    return None


# ================================================================== task 2: Fix cost
# Write fix_cost(found_at, cost). found_at is a list of stage names and cost maps stage names to
# costs. Return the total cost, counting unknown stages as 100.
# Why it works: Track where issues are found to show the value of early gates.

def fix_cost(found_at, cost):
    return sum(cost.get(s, 100) for s in found_at)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: First failing gate", [('first_failure([("design", {"a": True}), ("data", {"b": False})])', 'data'), ('first_failure([("x", {"a": True})])', None), ('first_failure([("x", {"a": False}), ("y", {"b": False})])', 'x')]))
    results.append(check("Task 2: Fix cost", [('fix_cost(["design", "test"], {"design": 1, "test": 10})', 11), ('fix_cost([], {"design": 1})', 0), ('fix_cost(["mystery"], {})', 100)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
