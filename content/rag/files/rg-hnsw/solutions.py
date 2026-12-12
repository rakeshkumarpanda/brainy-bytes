# 1.3 HNSW: graph search with motorways and side streets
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


# ================================================================== task 1: The level of a new vector
# Write hnsw_level(u, M) that returns floor(−ln(u) × 1 / ln(M)) for a random number 0 < u ≤ 1. Use
# math.log and math.floor.
# Why it works: Small u is rare, so high levels are rare.

import math

def hnsw_level(u, M):
    return math.floor(-math.log(u) / math.log(M))


# ================================================================== task 2: Greedy graph search
# Write greedy(points, links, q, start). points is a list of [x, y], links[i] lists the neighbours
# of point i. From start, repeatedly move to the neighbour closest to q (math.dist) if it is closer
# than the current point. Return the list of visited point indexes, start included.
# Why it works: The third test shows a local minimum: point 2 is nearer but unreachable.

import math

def greedy(points, links, q, start):
    path, cur = [start], start
    while True:
        best = cur
        for n in links[cur]:
            if math.dist(points[n], q) < math.dist(points[best], q):
                best = n
        if best == cur:
            return path
        cur = best
        path.append(cur)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The level of a new vector", [('hnsw_level(0.5, 16)', 0), ('hnsw_level(0.01, 16)', 1), ('hnsw_level(0.0001, 16)', 3), ('hnsw_level(1.0, 4)', 0)]))
    results.append(check("Task 2: Greedy graph search", [('greedy([[1, 1], [3, 2], [5, 1], [6, 4]], [[1], [0, 2], [1, 3], [2]], [6, 4], 0)', [0, 1, 2, 3]), ('greedy([[0, 0], [5, 5]], [[1], [0]], [0, 1], 0)', [0]), ('greedy([[0, 0], [2, 0], [9, 9]], [[1], [0], []], [8, 8], 0)', [0, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
