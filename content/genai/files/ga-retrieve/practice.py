# 2.1 Better retrieval: BM25, hybrid search and reranking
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


# ================================================================== task 1: Reciprocal rank fusion
# Write rrf(lists, k). lists is a list of rankings, each a list of document ids best first. Each
# list adds 1 / (k + rank) to a document, with rank starting at 1. Return the ids sorted by fused
# score, highest first, breaking ties by id in alphabetical order.
# Hint: A dict of running scores, enumerate from 1, then sort by minus the score and the id.

def rrf(lists, k):
    # your code here
    pass


# ================================================================== task 2: BM25 inverse document frequency
# Write idf_table(docs). docs is a list of strings. Split each on spaces in lower case. For every
# distinct term return ln(1 + (N − n + 0.5) / (n + 0.5)) rounded to 3 decimals, where N is the
# number of documents and n the number containing the term. Return a dict.
# Hint: Use a set of words per document, count documents per term, then apply the formula.

import math

def idf_table(docs):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Reciprocal rank fusion", [('rrf([["D3", "D1", "D5"], ["D1", "D4", "D3"]], 60)', ['D1', 'D3', 'D4', 'D5']), ('rrf([["a"], ["b"]], 60)', ['a', 'b']), ('rrf([["x", "y"]], 1)', ['x', 'y'])]))
    results.append(check("Task 2: BM25 inverse document frequency", [('idf_table(["a b", "a c"])', {'a': 0.182, 'b': 0.693, 'c': 0.693}), ('idf_table(["x"])', {'x': 0.288})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
