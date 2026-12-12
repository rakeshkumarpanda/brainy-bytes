# 2.3 Careers and revision
# Model solutions. Try practice.py first.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Skill gaps
# Write gaps(job, mine) that returns, in the order of job, the skills from the job list that are not
# in mine, comparing in lower case.
# Why it works: Run it against three real job posts.

def gaps(job, mine):
    have = {m.lower() for m in mine}
    return [s for s in job if s.lower() not in have]


# ================================================================== task 2: Weeks for a study plan
# Write weeks_needed(chapters, hours_each, per_week) that returns the whole number of weeks needed,
# rounding up.
# Why it works: Plan, then put the dates in a calendar.

import math

def weeks_needed(chapters, hours_each, per_week):
    return math.ceil(chapters * hours_each / per_week)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Skill gaps", [('gaps(["Embeddings", "pgvector", "Evaluation"], ["pgvector"])', ['Embeddings', 'Evaluation']), ('gaps(["A"], ["a"])', []), ('gaps([], ["x"])', [])]))
    results.append(check("Task 2: Weeks for a study plan", [('weeks_needed(33, 2, 6)', 11), ('weeks_needed(33, 2, 4)', 17), ('weeks_needed(1, 1, 10)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
