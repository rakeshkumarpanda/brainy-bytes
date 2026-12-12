# 5.4 Improving the question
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


# ================================================================== task 1: Make a follow up stand alone
# Write standalone(question, product). If product is None return the question unchanged. Otherwise
# replace the whole word it (lower case) with the PRODUCT. If the product still does not appear, add
# for the PRODUCT before the final question mark. Use the re module.
# Why it works: Real systems ask a small LLM, but the goal is the same.

import re

def standalone(question, product):
    if product is None:
        return question
    q = re.sub(r"\bit\b", f"the {product}", question)
    if product not in q:
        q = q.rstrip("?") + f" for the {product}?"
    return q


# ================================================================== task 2: Fuse several result lists
# Write fuse(lists, k=60) that returns ids sorted by summed 1 / (k + rank), rank from 1, highest
# first, ties by id.
# Why it works: Multi query retrieval is RRF over the lists from each phrasing.

def fuse(lists, k=60):
    s = {}
    for ranked in lists:
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Make a follow up stand alone", [('standalone("Can I return it?", "XJ-4471")', 'Can I return the XJ-4471?'), ('standalone("How long does a refund take?", "XJ-4471")', 'How long does a refund take for the XJ-4471?'), ('standalone("Hi?", None)', 'Hi?')]))
    results.append(check("Task 2: Fuse several result lists", [('fuse([["d1", "d2"], ["d2", "d1"], ["d1"]])', ['d1', 'd2']), ('fuse([["x"], ["y"]])', ['x', 'y'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
