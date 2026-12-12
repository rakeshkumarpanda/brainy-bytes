# 1.1 Evaluating agents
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


# ================================================================== task 1: pass@k and pass^k from trials
# Write pass_metrics(results). results is a dict from task id to a list of True or False trial
# results. Return a tuple (any_rate, all_rate): the fraction of tasks with at least one True, and
# the fraction with all True. Return (0, 0) for an empty dict.
# Why it works: Report both numbers, then pick the one that fits how the agent is used.

def pass_metrics(results):
    if not results:
        return (0, 0)
    n = len(results)
    any_rate = sum(1 for t in results.values() if any(t)) / n
    all_rate = sum(1 for t in results.values() if all(t)) / n
    return (any_rate, all_rate)


# ================================================================== task 2: Find regressions
# Write regressed(before, after, tol). Both are dicts from task id to pass rate. Return a sorted
# list of task ids in before whose rate dropped by more than tol (a task missing from after counts
# as 0).
# Why it works: A regression check on every change catches breakage before users do.

def regressed(before, after, tol):
    return sorted(t for t, r in before.items() if r - after.get(t, 0) > tol)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: pass@k and pass^k from trials", [('pass_metrics({"a": [True, True], "b": [True, False], "c": [False, False], "d": [True, True]})', (0.75, 0.5)), ('pass_metrics({})', (0, 0)), ('pass_metrics({"a": [True]})', (1.0, 1.0))]))
    results.append(check("Task 2: Find regressions", [('regressed({"a": 1.0, "b": 0.9}, {"a": 1.0, "b": 0.6}, 0.1)', ['b']), ('regressed({"a": 1.0, "b": 0.9}, {"a": 0.95}, 0.1)', ['b']), ('regressed({"a": 0.5}, {"a": 0.45}, 0.1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
