# 1.2 Agent memory
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: A safe memory path
# Write safe_path(path). Normalise it with posixpath.normpath. Return the normalised path if it
# equals "/memories" or starts with "/memories/". Otherwise return "blocked".
# Why it works: Checking "/memories" without the trailing slash would let "/memoriesX" through.

import posixpath

def safe_path(path):
    clean = posixpath.normpath(path)
    if clean == "/memories" or clean.startswith("/memories/"):
        return clean
    return "blocked"


# ================================================================== task 2: Recall the best memories
# Write recall(memories, query, today, top). memories is a list of (text, day) tuples. Score each as
# the number of shared lower case words between text and query, plus 1 / (1 + today - day). Return
# the texts of the top highest scores, best first.
# Why it works: Real systems often use embeddings for the match part, as in the RAG subject.

def recall(memories, query, today, top):
    q = set(query.lower().split())
    scored = []
    for text, day in memories:
        score = len(q & set(text.lower().split())) + 1 / (1 + today - day)
        scored.append((score, text))
    scored.sort(reverse=True)
    return [t for _, t in scored[:top]]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A safe memory path", [('safe_path("/memories/notes.md")', '/memories/notes.md'), ('safe_path("/memories/a/../b.md")', '/memories/b.md'), ('safe_path("/memories/../../etc/passwd")', 'blocked'), ('safe_path("/memoriesX/a")', 'blocked'), ('safe_path("/memories")', '/memories')]))
    results.append(check("Task 2: Recall the best memories", [('recall([("algebra on tuesday", 2), ("likes short answers", 1), ("algebra fractions hard", 4)], "algebra help", 5, 2)', ['algebra fractions hard', 'algebra on tuesday']), ('recall([], "x", 1, 3)', []), ('recall([("a", 1), ("b", 3)], "z", 3, 1)', ['b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
