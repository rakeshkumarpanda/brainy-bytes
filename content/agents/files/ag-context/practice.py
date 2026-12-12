# 1.1 Context engineering for agents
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


# ================================================================== task 1: Clear old tool results
# Write clear(history, keep). history is a list of (kind, text) tuples. Replace the text of every
# "tool_result" except the newest keep of them with "[cleared]". Return the new list. Other kinds
# stay as they are.
# Hint: Find the indexes of the results first, then decide which are old.

def clear(history, keep):
    # your code here
    pass


# ================================================================== task 2: Estimate tokens
# Write estimate(parts). parts is a list of strings. Use the rough rule of 4 characters per token,
# rounding each part up. Return the total.
# Hint: Rounding up: (n + 3) // 4.

def estimate(parts):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Clear old tool results", [('clear([("user", "q"), ("tool_result", "a"), ("tool_result", "b"), ("tool_result", "c")], 2)', [('user', 'q'), ('tool_result', '[cleared]'), ('tool_result', 'b'), ('tool_result', 'c')]), ('clear([("tool_result", "a")], 3)', [('tool_result', 'a')]), ('clear([("tool_use", "x"), ("tool_result", "a")], 0)', [('tool_use', 'x'), ('tool_result', '[cleared]')])]))
    results.append(check("Task 2: Estimate tokens", [('estimate(["abcd", "abcde"])', 3), ('estimate([])', 0), ('estimate(["x" * 400])', 100)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
