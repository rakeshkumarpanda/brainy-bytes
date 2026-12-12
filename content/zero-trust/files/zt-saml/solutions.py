# 4.2 SAML 2.0: assertions, the checks, XML pitfalls and Golden SAML
# Model solutions. Try practice.py first.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Check the conditions
# Write conditions(a, sp, now). a has "audience", "not_before", "not_on_or_after" (numbers). Return
# "audience", "early" or "late" for the first failure, else "ok". now equal to not_on_or_after
# counts as late.
# Why it works: These follow the SAML Conditions element.

def conditions(a, sp, now):
    if a["audience"] != sp:
        return "audience"
    if now < a["not_before"]:
        return "early"
    if now >= a["not_on_or_after"]:
        return "late"
    return "ok"


# ================================================================== task 2: Stop replayed assertions
# Write accept_all(ids) for a list of assertion IDs in arrival order. Return a list of True or
# False: True the first time an ID is seen, False for repeats.
# Why it works: Keep IDs at least as long as assertions stay valid.

def accept_all(ids):
    seen = set()
    out = []
    for i in ids:
        out.append(i not in seen)
        seen.add(i)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check the conditions", [('conditions({"audience": "s", "not_before": 0, "not_on_or_after": 10}, "s", 5)', 'ok'), ('conditions({"audience": "x", "not_before": 0, "not_on_or_after": 10}, "s", 5)', 'audience'), ('conditions({"audience": "s", "not_before": 6, "not_on_or_after": 10}, "s", 5)', 'early'), ('conditions({"audience": "s", "not_before": 0, "not_on_or_after": 10}, "s", 10)', 'late')]))
    results.append(check("Task 2: Stop replayed assertions", [('accept_all(["_a", "_b", "_a"])', [True, True, False]), ('accept_all([])', []), ('accept_all(["_x", "_x", "_x"])', [True, False, False])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
