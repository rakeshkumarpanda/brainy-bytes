# 6.4 Evaluating RAG end to end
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


# ================================================================== task 1: Groundedness by sentence
# Write groundedness(answer, context). Split the answer into sentences on ., dropping empty pieces.
# A sentence is supported when every one of its lower case words, with punctuation stripped, appears
# in the lower case context words. Return the share of supported sentences rounded to 2 decimals, or
# 0.0 for no sentences.
# Why it works: An LLM judge replaces the word test, but the shape is the same.

def groundedness(answer, context):
    ctx = {w.strip(".,?!").lower() for w in context.split()}
    sents = [s.strip() for s in answer.split(".") if s.strip()]
    if not sents:
        return 0.0
    ok = sum(all(w.strip(".,?!").lower() in ctx for w in s.split()) for s in sents)
    return round(ok / len(sents), 2)


# ================================================================== task 2: A regression gate
# Write gate(base, cand, tol). All three are dicts keyed by metric name, where higher is better.
# Return a sorted list of metrics where base - cand is greater than tol for that metric (compare
# after rounding the drop to 6 decimals).
# Why it works: Run it in CI and fail the build when the list is not empty.

def gate(base, cand, tol):
    return sorted(m for m in base if round(base[m] - cand[m], 6) > tol[m])


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Groundedness by sentence", [('groundedness("Refunds take 7 days. You get a gift.", "Refunds take 7 days.")', 0.5), ('groundedness("Refunds take 7 days.", "refunds take 7 days to arrive")', 1.0), ('groundedness("", "x")', 0.0)]))
    results.append(check("Task 2: A regression gate", [('gate({"hit": 0.86, "mrr": 0.71}, {"hit": 0.88, "mrr": 0.66}, {"hit": 0.01, "mrr": 0.03})', ['mrr']), ('gate({"a": 0.5}, {"a": 0.49}, {"a": 0.01})', []), ('gate({"a": 0.9, "b": 0.9}, {"a": 0.1, "b": 0.1}, {"a": 0.0, "b": 0.0})', ['a', 'b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
