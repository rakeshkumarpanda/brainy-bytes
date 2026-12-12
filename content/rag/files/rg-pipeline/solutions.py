# 2.1 The full RAG pipeline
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


# ================================================================== task 1: Assemble context within a budget
# Write assemble(hits, budget, floor). hits is a list of (score, text), best first. Skip hits with
# score below floor and texts already taken. Count tokens as words. Stop at the first hit that would
# go over the budget. Return the list of texts.
# Why it works: This is the assembly step from the lesson.

def assemble(hits, budget, floor):
    out, used = [], 0
    for score, text in hits:
        if score < floor or text in out:
            continue
        n = len(text.split())
        if used + n > budget:
            break
        out.append(text)
        used += n
    return out


# ================================================================== task 2: Check citation numbers
# Write bad_citations(answer, n_sources) that returns a sorted list of the distinct numbers in [n]
# markers that are not between 1 and n_sources. Use the re module.
# Why it works: Run this before showing any answer.

import re

def bad_citations(answer, n_sources):
    nums = {int(d) for d in re.findall(r"\[(\d+)\]", answer)}
    return sorted(n for n in nums if not 1 <= n <= n_sources)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Assemble context within a budget", [('assemble([(0.9, "a b"), (0.8, "a b"), (0.7, "c d e"), (0.6, "f")], 5, 0.5)', ['a b', 'c d e']), ('assemble([(0.9, "x y z"), (0.4, "w")], 10, 0.5)', ['x y z']), ('assemble([(0.9, "a b c")], 2, 0.1)', [])]))
    results.append(check("Task 2: Check citation numbers", [('bad_citations("A [1] and B [3].", 2)', [3]), ('bad_citations("Fine [1][2].", 2)', []), ('bad_citations("[0] [5] [5]", 4)', [0, 5])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
