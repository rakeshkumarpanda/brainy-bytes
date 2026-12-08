# 4.2 The vector database landscape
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


# ================================================================== task 1: Weighted shortlist
# Write shortlist(needs, fit). needs maps a need to its weight. fit maps an option to a dict of need
# scores. Return the options sorted by total weighted score, highest first, ties by name.
# Hint: Compute a total per option, then sort by minus total and name.

def shortlist(needs, fit):
    # your code here
    pass


# ================================================================== task 2: A tiny vector store
# Write a class Store with upsert(id, vec) (replace if the id exists) and search(vec, k) returning
# the ids of the k nearest by Euclidean distance (math.dist), ties by id. Then demo() returns the
# result of the calls in the test.
# Hint: A dict keeps one vector per id, so upsert is just assignment.

import math

class Store:
    def __init__(self):
        self.rows = {}
    # your code here

def demo():
    s = Store()
    s.upsert("a", [0, 0]); s.upsert("b", [5, 5]); s.upsert("a", [9, 9])
    return s.search([8, 8], 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Weighted shortlist", [('shortlist({"a": 2, "b": 1}, {"X": {"a": 2, "b": 0}, "Y": {"a": 1, "b": 2}})', ['X', 'Y']), ('shortlist({"a": 1}, {"P": {"a": 1}, "M": {"a": 1}})', ['M', 'P'])]))
    results.append(check("Task 2: A tiny vector store", [('demo()', ['a', 'b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
