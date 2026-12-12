# 1.1 Exact nearest neighbour search: the baseline every index is measured against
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


# ================================================================== task 1: Exact top k by Euclidean distance
# Write knn(q, vectors, k). vectors is a list of lists. Return the indexes of the k vectors nearest
# to q by Euclidean distance, nearest first, breaking ties by the smaller index. Use math.dist.
# Why it works: This is the flat index that every other index is measured against.

import math

def knn(q, vectors, k):
    return sorted(range(len(vectors)), key=lambda i: (math.dist(q, vectors[i]), i))[:k]


# ================================================================== task 2: Work of a search
# Write work(n, d, queries) that returns the total multiply-adds for exact search of queries
# questions over n vectors of d dimensions, and speedup(n, scanned) that returns n / scanned rounded
# to 1 decimal, the speed up of an index that only scans scanned vectors.
# Why it works: Engineers do this sum before choosing an index.

def work(n, d, queries):
    return n * d * queries

def speedup(n, scanned):
    return round(n / scanned, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Exact top k by Euclidean distance", [('knn([0, 0], [[3, 4], [1, 0], [0, 2]], 2)', [1, 2]), ('knn([5, 5], [[1, 2], [4, 4.5], [5.5, 5], [9, 1]], 1)', [2]), ('knn([0], [[1], [-1], [2]], 2)', [0, 1])]))
    results.append(check("Task 2: Work of a search", [('work(1000, 4, 1)', 4000), ('work(10, 10, 3)', 300), ('speedup(1000000, 3000)', 333.3), ('speedup(48, 16)', 3.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
