# 2.2 Capstone: Ask the Handbook
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Fuse two lists
# Write rrf(a, b, k=60) that fuses two ranked lists of ids with reciprocal rank fusion (rank from 1)
# and returns ids sorted by score, highest first, ties by id.
# Hint: Loop over both lists and add 1 / (k + rank).

def rrf(a, b, k=60):
    # your code here
    pass


# ================================================================== task 2: Milestone progress
# Write next_milestone(plan). plan is a list of (name, done) pairs in order. Return the name of the
# first milestone not done, or "shipped" if all are done.
# Hint: Return the first name whose flag is False.

def next_milestone(plan):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fuse two lists", [('rrf(["c2", "c1"], ["c1", "c3"])', ['c1', 'c2', 'c3']), ('rrf(["x"], [])', ['x']), ('rrf([], [])', [])]))
    results.append(check("Task 2: Milestone progress", [('next_milestone([("ingest", True), ("search", False), ("answer", False)])', 'search'), ('next_milestone([("a", True)])', 'shipped'), ('next_milestone([("a", False), ("b", True)])', 'a')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
