# 5.3 Re-ranking: a careful second look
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


# ================================================================== task 1: Re-rank a shortlist
# Write rerank(question, shortlist, score, k). shortlist is a list of texts and score(question,
# text) returns a number. Return the k texts with the highest scores, best first, ties by original
# order.
# Why it works: Swap the lambda for CrossEncoder.predict in real code.

def rerank(question, shortlist, score, k):
    scored = [(score(question, t), -i, t) for i, t in enumerate(shortlist)]
    return [t for _, _, t in sorted(scored, reverse=True)[:k]]


# ================================================================== task 2: Mean reciprocal rank
# Write mrr(results, right). results is a list of ranked id lists, right the list of correct ids,
# one per question. Each question scores 1 / position of its right id (from 1), or 0 if missing.
# Return the mean rounded to 3 decimals.
# Why it works: The standard number for "how high is the right answer".

def mrr(results, right):
    total = 0
    for ranked, r in zip(results, right):
        if r in ranked:
            total += 1 / (ranked.index(r) + 1)
    return round(total / len(results), 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Re-rank a shortlist", [('rerank("q", ["aa", "b", "ccc"], lambda q, t: len(t), 2)', ['ccc', 'aa']), ('rerank("q", ["x", "y"], lambda q, t: 1, 1)', ['x'])]))
    results.append(check("Task 2: Mean reciprocal rank", [('mrr([["a", "b"], ["c", "d"]], ["b", "c"])', 0.75), ('mrr([["a"]], ["z"])', 0.0), ('mrr([["x", "y", "z", "w"]], ["w"])', 0.25)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
