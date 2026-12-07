# 2.2 Similarity and distance: cosine, dot product, Euclidean and Hamming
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


# ================================================================== task 1: Cosine similarity
# Write cosine(a, b) for two equal length lists of numbers. Return the cosine similarity rounded to
# 4 decimals. If either vector has length 0, return 0.0.
# Why it works: Every vector database computes this billions of times a day.

import math

def cosine(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return round(sum(x * y for x, y in zip(a, b)) / (na * nb), 4)


# ================================================================== task 2: Rank pages by a chosen measure
# Write rank(query, pages, measure). pages maps a name to a vector. measure is "cosine", "dot" or
# "l2". Return the names ordered from closest to farthest (biggest similarity first for cosine and
# dot, smallest distance first for l2). Break ties by name.
# Why it works: The same trick is why pgvector returns the negative inner product.

import math

def rank(query, pages, measure):
    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))
    def score(v):
        if measure == "dot":
            return -dot(query, v)
        if measure == "cosine":
            return -dot(query, v) / (math.sqrt(dot(query, query)) * math.sqrt(dot(v, v)))
        return math.dist(query, v)
    return sorted(pages, key=lambda n: (round(score(pages[n]), 12), n))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Cosine similarity", [('cosine([1, 0], [0, 1])', 0.0), ('cosine([3, 1], [6, 2])', 1.0), ('cosine([1, 2], [2, 1])', 0.8), ('cosine([0, 0], [1, 1])', 0.0)]))
    results.append(check("Task 2: Rank pages by a chosen measure", [('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "cosine")', ['C', 'A', 'B']), ('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "dot")', ['C', 'A', 'B']), ('rank([3, 1], {"A": [2, 2], "B": [3, -1], "C": [6, 2]}, "l2")', ['A', 'B', 'C'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
