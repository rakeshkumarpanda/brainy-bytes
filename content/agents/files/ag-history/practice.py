# 2.1 How agents grew: from Shakey to open standards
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


# ================================================================== task 1: Check preconditions
# Write apply(state, pre, add, delete). state, pre, add and delete are sets of facts. If every fact
# in pre is in state, return the new state (state minus delete, plus add) as a sorted list.
# Otherwise return None.
# Hint: pre <= state checks that pre is a subset of state.

def apply(state, pre, add, delete):
    # your code here
    pass


# ================================================================== task 2: Sort and count milestones
# Write by_era(events). events is a list of [year, name, era]. Return a dict from era to the list of
# names in that era, sorted by year (and by name for equal years).
# Hint: Sort the whole list first, then group with setdefault.

def by_era(events):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check preconditions", [('apply({"a", "b"}, {"a"}, {"c"}, {"a"})', ['b', 'c']), ('apply({"a"}, {"b"}, {"c"}, set())', None), ('apply(set(), set(), {"x"}, set())', ['x'])]))
    results.append(check("Task 2: Sort and count milestones", [('by_era([[2024, "MCP", "std"], [1971, "STRIPS", "classic"], [2025, "A2A", "std"]])', {'std': ['MCP', 'A2A'], 'classic': ['STRIPS']}), ('by_era([])', {}), ('by_era([[2025, "B", "x"], [2025, "A", "x"]])', {'x': ['A', 'B']})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
