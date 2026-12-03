# 1.1 What AI security and responsible AI are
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


# ================================================================== task 1: Pick the CIA goal
# Write goal(problem). Return "C" if the text contains "leak" or "copy", "A" if it contains "slow"
# or "flood", otherwise "I". Check in that order and ignore upper or lower case.
# Hint: Lower case first, then three checks.

def goal(problem):
    # your code here
    pass


# ================================================================== task 2: Rank risks
# Write rank(risks). Each risk is a tuple (name, likelihood, impact). Return the names sorted by
# likelihood times impact, highest first. Keep the original order for equal scores.
# Hint: sorted is stable, so ties keep their order.

def rank(risks):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick the CIA goal", [('goal("Model may LEAK phone numbers")', 'C'), ('goal("flood of prompts")', 'A'), ('goal("poisoned data")', 'I'), ('goal("someone could copy the model")', 'C')]))
    results.append(check("Task 2: Rank risks", [('rank([("a", 1, 2), ("b", 4, 4), ("c", 2, 5)])', ['b', 'c', 'a']), ('rank([("x", 2, 2), ("y", 1, 4)])', ['x', 'y']), ('rank([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
