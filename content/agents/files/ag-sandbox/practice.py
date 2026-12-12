# 2.2 Letting agents run code safely: sandboxes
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


# ================================================================== task 1: Allowlist the calls
# Write blocked_calls(calls, allowed). calls is a list of function names a program would call,
# allowed is a set. Return the sorted list of distinct names not in allowed.
# Hint: A set difference, then sorted.

def blocked_calls(calls, allowed):
    # your code here
    pass


# ================================================================== task 2: A step budget
# Write count_steps(n, budget) for a loop that runs n passes of 3 steps each. Return ["finished",
# steps] if 3n fits in the budget, else ["stopped", budget].
# Hint: Compare 3n with the budget.

def count_steps(n, budget):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Allowlist the calls", [('blocked_calls(["print", "open", "eval", "open"], {"print", "sum"})', ['eval', 'open']), ('blocked_calls([], {"x"})', []), ('blocked_calls(["sum"], {"sum"})', [])]))
    results.append(check("Task 2: A step budget", [('count_steps(5, 100)', ['finished', 15]), ('count_steps(50, 100)', ['stopped', 100]), ('count_steps(0, 10)', ['finished', 0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
