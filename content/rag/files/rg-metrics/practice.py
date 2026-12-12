# 2.3 Measuring retrieval quality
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


# ================================================================== task 1: Precision and recall at k
# Write precision_recall(rels, total, k). rels lists the relevance of each result in rank order (0
# means not relevant). Return a tuple of precision@k and recall@k, each rounded to 3 decimals.
# Hint: Count results above 0 in the first k.

def precision_recall(rels, total, k):
    # your code here
    pass


# ================================================================== task 2: nDCG at k
# Write ndcg(rels, k) with gain 2**rel - 1 and discount log2(rank + 1), ranks from 1. Divide by the
# DCG of the same values sorted best first. Return 0.0 if the ideal DCG is 0, otherwise round to 3
# decimals.
# Hint: Write a small dcg helper and call it twice.

import math

def ndcg(rels, k):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Precision and recall at k", [('precision_recall([0, 2, 1, 0, 2], 3, 5)', (0.6, 1.0)), ('precision_recall([0, 0, 1], 4, 3)', (0.333, 0.25)), ('precision_recall([0, 0], 2, 2)', (0.0, 0.0))]))
    results.append(check("Task 2: nDCG at k", [('ndcg([0, 2, 1, 0, 2], 5)', 0.659), ('ndcg([2, 2, 1, 0, 0], 5)', 1.0), ('ndcg([0, 0], 2)', 0.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
