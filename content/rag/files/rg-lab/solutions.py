# 3.1 Set up your RAG lab: pgvector, a local embedding model and starter code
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


# ================================================================== task 1: Write a pgvector literal
# Write to_pgvector(v) that turns a list of numbers into the pgvector text format: square brackets
# around the numbers joined by commas with no spaces. Use repr of float for floats and str for ints.
# Why it works: Client libraries do exactly this when they send a vector.

def to_pgvector(v):
    return "[" + ",".join(repr(x) if isinstance(x, float) else str(x) for x in v) + "]"


# ================================================================== task 2: Check vectors against a column size
# Write bad_rows(vectors, dims). vectors is a list of lists. Return the indexes (starting at 0) of
# vectors whose length is not dims, or that contain a value that is not a finite number (use
# math.isfinite).
# Why it works: pgvector rejects NaN and infinity, so catching them early gives clearer errors.

import math

def bad_rows(vectors, dims):
    return [i for i, v in enumerate(vectors) if len(v) != dims or not all(math.isfinite(x) for x in v)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write a pgvector literal", [('to_pgvector([1, 2, 3])', '[1,2,3]'), ('to_pgvector([0.5, -0.25])', '[0.5,-0.25]'), ('to_pgvector([])', '[]')]))
    results.append(check("Task 2: Check vectors against a column size", [('bad_rows([[1, 2], [1], [3, 4]], 2)', [1]), ('bad_rows([[1, float("nan")], [0, 0]], 2)', [0]), ('bad_rows([], 3)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
