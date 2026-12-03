# 2.2 Human oversight and automation bias
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Route by confidence
# Write route(conf, threshold, high_impact). Return "human" if conf is below threshold or
# high_impact is True, otherwise "auto".
# Hint: Two reasons to send to a human.

def route(conf, threshold, high_impact):
    # your code here
    pass


# ================================================================== task 2: Override rate
# Write override_rate(log). log is a list of (ai_decision, final_decision) pairs. Return the share
# where they differ, rounded to 3 decimals. Return 0.0 for an empty log.
# Hint: Count pairs that differ.

def override_rate(log):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Route by confidence", [('route(0.95, 0.9, False)', 'auto'), ('route(0.5, 0.9, False)', 'human'), ('route(0.99, 0.9, True)', 'human')]))
    results.append(check("Task 2: Override rate", [('override_rate([("a", "a"), ("a", "b")])', 0.5), ('override_rate([])', 0.0), ('override_rate([("x", "x")] * 999 + [("x", "y")])', 0.001)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
