# 2.2 Evaluating RAG: retrieval and answer quality
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Mean reciprocal rank
# Write mrr(results). results is a list of pairs [retrieved, relevant], where retrieved is a list of
# ids best first and relevant a list of ids. For each pair take 1 / rank of the first retrieved id
# that is relevant (0 if none). Return the average rounded to 3 decimals, or 0.0 for an empty list.
# Hint: Loop with enumerate from 1 and break at the first hit.

def mrr(results):
    # your code here
    pass


# ================================================================== task 2: nDCG for one ranking
# Write ndcg(gains). gains lists the relevance of each returned result in order (numbers 0 or more).
# DCG = sum of gain / log2(position + 1) with positions from 1. Return DCG divided by the DCG of the
# gains sorted high to low, rounded to 3 decimals. Return 0.0 if the ideal DCG is 0.
# Hint: Write a small dcg helper and call it twice.

import math

def ndcg(gains):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mean reciprocal rank", [('mrr([[["a", "b"], ["b"]], [["c"], ["c"]]])', 0.75), ('mrr([[["x", "y", "z"], ["q"]]])', 0.0), ('mrr([])', 0.0), ('mrr([[["a", "b", "c"], ["c", "b"]]])', 0.5)]))
    results.append(check("Task 2: nDCG for one ranking", [('ndcg([2, 0, 1])', 0.95), ('ndcg([3, 2, 1])', 1.0), ('ndcg([0, 0])', 0.0), ('ndcg([0, 1])', 0.631)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
