# 2.3 Careers in generative AI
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


# ================================================================== task 1: Weeks to finish
# Write weeks(hours, per_week). hours is a list of stage hours. Return the total hours divided by
# per_week, rounded up to a whole number.
# Why it works: Add a few spare weeks for exams, festivals and life.

import math

def weeks(hours, per_week):
    return math.ceil(sum(hours) / per_week)


# ================================================================== task 2: Missing skills
# Write missing(have, need). Both are lists of skill names. Compare them in lower case. Return the
# sorted lower case skills in need that are not in have.
# Why it works: Use the result as your next month’s study list.

def missing(have, need):
    h = {s.lower() for s in have}
    return sorted({s.lower() for s in need} - h)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Weeks to finish", [('weeks([40, 30, 25, 45, 45, 35, 35, 80], 8)', 42), ('weeks([10, 10], 5)', 4), ('weeks([1], 10)', 1)]))
    results.append(check("Task 2: Missing skills", [('missing(["Python", "git"], ["python", "RAG", "Evals"])', ['evals', 'rag']), ('missing(["a"], ["A"])', []), ('missing([], ["sql"])', ['sql'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
