# 1.2 IVF: search only the nearest clusters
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


# ================================================================== task 1: Assign vectors to centroids
# Write assign(points, centroids). Return a list with, for every point, the index of its nearest
# centroid by Euclidean distance (math.dist). Ties go to the smaller index.
# Why it works: This is the assign step of k-means and of adding vectors to an IVF index.

import math

def assign(points, centroids):
    return [min(range(len(centroids)), key=lambda j: (math.dist(p, centroids[j]), j)) for p in points]


# ================================================================== task 2: Estimate IVF work
# Write ivf_cost(n, nlist, nprobe) that returns the vectors compared by one query: nprobe × n /
# nlist (as an int, rounded down) plus nlist for the centroids. If nprobe is larger than nlist,
# treat it as nlist.
# Why it works: Use it to compare settings before you run anything.

def ivf_cost(n, nlist, nprobe):
    nprobe = min(nprobe, nlist)
    return nprobe * n // nlist + nlist


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Assign vectors to centroids", [('assign([[0, 0], [9, 9], [1, 1]], [[0, 0], [10, 10]])', [0, 1, 0]), ('assign([[5, 5]], [[0, 0], [10, 10]])', [0]), ('assign([], [[1, 1]])', [])]))
    results.append(check("Task 2: Estimate IVF work", [('ivf_cost(1000000, 1000, 10)', 11000), ('ivf_cost(10000000, 4000, 20)', 54000), ('ivf_cost(100, 10, 50)', 110)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
