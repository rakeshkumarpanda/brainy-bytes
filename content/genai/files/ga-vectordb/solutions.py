# 1.1 Vector databases: search by meaning at scale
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


# ================================================================== task 1: Exact top k search
# Write top_k(query, store, k). store maps a name to a vector (list of numbers). Return the k names
# with the highest cosine similarity to query, best first. Break ties by name in alphabetical order.
# Why it works: This is a flat index, the exact baseline every ANN index is measured against.

import math

def top_k(query, store, k):
    def cos(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))
    ranked = sorted(store, key=lambda n: (-round(cos(query, store[n]), 12), n))
    return ranked[:k]


# ================================================================== task 2: Recall of an approximate search
# Write recall_at_k(approx, exact). Both are lists of ids, the approximate result and the true top
# k. Return the fraction of exact ids that appear in approx, rounded to 3 decimals. Return 1.0 if
# exact is empty.
# Why it works: Teams plot this against latency to pick index settings.

def recall_at_k(approx, exact):
    if not exact:
        return 1.0
    got = set(approx)
    return round(sum(1 for e in exact if e in got) / len(exact), 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Exact top k search", [('top_k([1, 0], {"a": [1, 0], "b": [0, 1], "c": [1, 1]}, 2)', ['a', 'c']), ('top_k([0, 2], {"x": [0, 5], "y": [3, 4]}, 1)', ['x']), ('top_k([1, 1], {"p": [2, 2], "q": [1, 1], "r": [1, -1]}, 3)', ['p', 'q', 'r'])]))
    results.append(check("Task 2: Recall of an approximate search", [('recall_at_k([1, 2, 3], [1, 2, 3])', 1.0), ('recall_at_k([1, 5, 9], [1, 2, 3])', 0.333), ('recall_at_k([4, 2, 1, 7], [1, 2, 3, 4])', 0.75), ('recall_at_k([], [])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
