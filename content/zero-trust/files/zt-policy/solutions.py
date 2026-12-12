# 2.1 The policy engine: PEP, PE, PA, trust algorithms and continuous evaluation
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


# ================================================================== task 1: A criteria based check
# Write allow(s). s is a dict of booleans. Return True only if "passkey", "compliant" and
# "allowed_country" are all True.
# Why it works: Criteria based algorithms are easy to explain to auditors.

def allow(s):
    return s["passkey"] and s["compliant"] and s["allowed_country"]


# ================================================================== task 2: Score threshold
# Write decide(signals, weights, need). Add the weight of each signal that is True. Return "allow"
# if the total is at least need, "step up" if within 20 below, otherwise "deny".
# Why it works: Step up gives people a way forward instead of a hard stop.

def decide(signals, weights, need):
    total = sum(w for k, w in weights.items() if signals.get(k))
    if total >= need:
        return "allow"
    if total >= need - 20:
        return "step up"
    return "deny"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A criteria based check", [('allow({"passkey": True, "compliant": True, "allowed_country": True})', True), ('allow({"passkey": True, "compliant": False, "allowed_country": True})', False)]))
    results.append(check("Task 2: Score threshold", [('decide({"a": True, "b": True}, {"a": 50, "b": 40}, 85)', 'allow'), ('decide({"a": True, "b": False}, {"a": 50, "b": 40}, 60)', 'step up'), ('decide({"a": False, "b": False}, {"a": 50, "b": 40}, 60)', 'deny')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
