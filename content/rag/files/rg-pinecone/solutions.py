# 2.1 Pinecone: a managed vector database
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
# Write rrf(lists, k=60). lists is a list of ranked id lists, best first. Each id earns 1 / (k +
# rank) for every list it is in, with rank starting at 1. Return the ids sorted by total score,
# highest first. Break ties by id.
# Why it works: The same fusion the Pinecone docs suggest for merging keyword and meaning results.

def rrf(lists, k=60):
    score = {}
    for ranked in lists:
        for rank, doc in enumerate(ranked, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score, key=lambda d: (-score[d], d))


# ================================================================== task 2: A Pinecone style filter
# Write passes(meta, flt). flt maps a field to one condition: {"$eq": v} or {"$in": [values]}.
# Return True only if every condition holds. A missing field fails.
# Why it works: Real filters add $ne, $gt, $gte, $lt, $lte, $nin, $and and $or.

def passes(meta, flt):
    for field, cond in flt.items():
        if field not in meta:
            return False
        if "$eq" in cond and meta[field] != cond["$eq"]:
            return False
        if "$in" in cond and meta[field] not in cond["$in"]:
            return False
    return True


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Reciprocal rank fusion", [('rrf([["a", "b", "c"], ["b", "d", "a"]])', ['b', 'a', 'd', 'c']), ('rrf([["x"]])', ['x']), ('rrf([["p", "q"], ["q", "p"]])', ['p', 'q'])]))
    results.append(check("Task 2: A Pinecone style filter", [('passes({"category": "policy"}, {"category": {"$eq": "policy"}})', True), ('passes({"lang": "hi"}, {"lang": {"$in": ["en", "ta"]}})', False), ('passes({}, {"x": {"$eq": 1}})', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
