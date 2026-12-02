# 2.2 Evaluating RAG: retrieval and answer quality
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


# ================================================================== task 1: Mean reciprocal rank
# Write mrr(results). results is a list of pairs [retrieved, relevant], where retrieved is a list of
# ids best first and relevant a list of ids. For each pair take 1 / rank of the first retrieved id
# that is relevant (0 if none). Return the average rounded to 3 decimals, or 0.0 for an empty list.
# Why it works: MRR is a standard retrieval metric in search and RAG.

def mrr(results):
    if not results:
        return 0.0
    total = 0.0
    for retrieved, relevant in results:
        rel = set(relevant)
        for rank, d in enumerate(retrieved, start=1):
            if d in rel:
                total += 1 / rank
                break
    return round(total / len(results), 3)


# ================================================================== task 2: nDCG for one ranking
# Write ndcg(gains). gains lists the relevance of each returned result in order (numbers 0 or more).
# DCG = sum of gain / log2(position + 1) with positions from 1. Return DCG divided by the DCG of the
# gains sorted high to low, rounded to 3 decimals. Return 0.0 if the ideal DCG is 0.
# Why it works: nDCG is the usual metric when relevance has grades.

import math

def ndcg(gains):
    dcg = lambda g: sum(x / math.log2(i + 1) for i, x in enumerate(g, start=1))
    ideal = dcg(sorted(gains, reverse=True))
    return round(dcg(gains) / ideal, 3) if ideal else 0.0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mean reciprocal rank", [('mrr([[["a", "b"], ["b"]], [["c"], ["c"]]])', 0.75), ('mrr([[["x", "y", "z"], ["q"]]])', 0.0), ('mrr([])', 0.0), ('mrr([[["a", "b", "c"], ["c", "b"]]])', 0.5)]))
    results.append(check("Task 2: nDCG for one ranking", [('ndcg([2, 0, 1])', 0.95), ('ndcg([3, 2, 1])', 1.0), ('ndcg([0, 0])', 0.0), ('ndcg([0, 1])', 0.631)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
