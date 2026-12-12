# 1.3 A RAG app on pgvector in Python and TypeScript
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


# ================================================================== task 1: Batch for embedding calls
# Write make_batches(items, size) that returns a list of lists, each at most size long, keeping
# order.
# Why it works: Every embedding API has a batch limit. Batching cuts calls and cost.

def make_batches(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


# ================================================================== task 2: Check citations
# Write valid_citations(answer, n_sources). Find every [number] in the answer and return the sorted
# list of distinct numbers between 1 and n_sources. Use the re module.
# Why it works: Flag answers whose citations point at nothing.

import re

def valid_citations(answer, n_sources):
    nums = {int(m) for m in re.findall(r"\[(\d+)\]", answer)}
    return sorted(n for n in nums if 1 <= n <= n_sources)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Batch for embedding calls", [('make_batches([1, 2, 3, 4, 5], 2)', [[1, 2], [3, 4], [5]]), ('make_batches([], 3)', []), ('make_batches(["a"], 64)', [['a']])]))
    results.append(check("Task 2: Check citations", [('valid_citations("Refunds take 5 days [1]. Gift cards [2][1].", 3)', [1, 2]), ('valid_citations("See [4] and [0].", 3)', []), ('valid_citations("No sources.", 2)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
