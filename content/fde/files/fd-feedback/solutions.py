# 6.3 The field to product feedback loop
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Jaccard similarity of two issues
# Write jaccard(a, b) for two issue texts. Lower case both, split on spaces into sets of words, and
# return the number of shared words divided by the number of distinct words in either, rounded to 2
# decimal places. Return 0.0 when both are empty.
# Why it works: A simple, explainable score is the right first sort for field notes.

def jaccard(a, b):
    x, y = set(a.lower().split()), set(b.lower().split())
    if not x | y:
        return 0.0
    return round(len(x & y) / len(x | y), 2)


# ================================================================== task 2: Revenue at stake
# Write at_stake(arr, hits). arr maps an account name to its ARR. hits maps an account name to
# "blocked" or "risk". Blocked counts its full ARR, risk counts half. Ignore accounts that are not
# in arr. Return the total as an integer.
# Why it works: A rough, visible number makes product weigh a request against the rest of the
# roadmap.

def at_stake(arr, hits):
    weight = {"blocked": 1.0, "risk": 0.5}
    return int(sum(arr[a] * weight[k] for a, k in hits.items() if a in arr))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Jaccard similarity of two issues", [('jaccard("csv export fails", "csv export times out")', 0.4), ('jaccard("Login loop", "login LOOP")', 1.0), ('jaccard("purple theme", "csv export")', 0.0), ('jaccard("", "")', 0.0)]))
    results.append(check("Task 2: Revenue at stake", [('at_stake({"Bank": 600000, "Retail": 400000}, {"Bank": "blocked", "Retail": "risk"})', 800000), ('at_stake({"A": 100}, {"A": "risk"})', 50), ('at_stake({"A": 100}, {"B": "blocked"})', 0), ('at_stake({}, {})', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
