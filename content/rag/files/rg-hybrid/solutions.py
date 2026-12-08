# 5.2 Hybrid search: keywords and meaning together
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


# ================================================================== task 1: Reciprocal rank fusion
# Write rrf(lists, k=60) taking ranked id lists (best first) and returning ids sorted by total 1 /
# (k + rank), rank from 1, highest first, ties by id.
# Why it works: Only positions matter, so scales never need matching.

def rrf(lists, k=60):
    s = {}
    for ranked in lists:
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))


# ================================================================== task 2: Weighted fusion
# Write weighted(keyword, meaning, alpha). Both are dicts of id to score. Min max scale each dict to
# 0..1 (if all values are equal, use 1 for each), treat missing ids as 0, and return ids sorted by
# alpha × meaning + (1 - alpha) × keyword, highest first, ties by id.
# Why it works: Tune alpha on labelled questions, never by feel.

def weighted(keyword, meaning, alpha):
    def norm(s):
        if not s:
            return {}
        lo, hi = min(s.values()), max(s.values())
        return {d: (v - lo) / (hi - lo) if hi > lo else 1.0 for d, v in s.items()}
    kn, mn = norm(keyword), norm(meaning)
    ids = set(kn) | set(mn)
    score = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in ids}
    return sorted(score, key=lambda d: (-score[d], d))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Reciprocal rank fusion", [('rrf([["doc5", "doc1"], ["doc2", "doc3", "doc5", "doc4", "doc1"]])', ['doc5', 'doc1', 'doc2', 'doc3', 'doc4']), ('rrf([["a"], ["b"]])', ['a', 'b'])]))
    results.append(check("Task 2: Weighted fusion", [('weighted({"a": 9, "b": 1}, {"b": 0.9, "a": 0.5, "c": 0.4}, 0.5)', ['a', 'b', 'c']), ('weighted({}, {"x": 0.2, "y": 0.8}, 1.0)', ['y', 'x'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
