# 2.3 Filtered search: nearest, but only these
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Rows after post filtering
# Write post_filter(candidates, allowed, k). candidates is a list of (id, category) pairs, nearest
# first. Return the ids of the first k candidates whose category is in the set allowed.
# Hint: A list comprehension with a condition, then slice to k.

def post_filter(candidates, allowed, k):
    # your code here
    pass


# ================================================================== task 2: A small metadata filter
# Write matches(meta, flt). flt maps a field to a dict with any of the keys "eq", "in" and "gte".
# Return True only if every condition holds for meta. A missing field fails.
# Hint: Loop over the conditions and return False at the first one that fails.

def matches(meta, flt):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Rows after post filtering", [('post_filter([(1, "a"), (2, "b"), (3, "a"), (4, "a")], {"a"}, 2)', [1, 3]), ('post_filter([(1, "a"), (2, "b")], {"c"}, 5)', []), ('post_filter([(5, "x"), (6, "y")], {"x", "y"}, 5)', [5, 6])]))
    results.append(check("Task 2: A small metadata filter", [('matches({"lang": "en", "year": 2026}, {"lang": {"in": ["en", "ta"]}, "year": {"gte": 2025}})', True), ('matches({"lang": "hi"}, {"lang": {"eq": "en"}})', False), ('matches({}, {"year": {"gte": 1}})', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
