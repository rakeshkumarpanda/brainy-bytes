# 1.1 Identity threat detection and response: signals, sessions and shared signals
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


# ================================================================== task 1: Impossible travel
# Write impossible(km, minutes, limit=900). Return True if the speed in km per hour is above limit.
# If minutes is 0, return True when km is above 0.
# Why it works: Real tools also ignore known VPN exits and company proxies to cut false alarms.

def impossible(km, minutes, limit=900):
    if minutes == 0:
        return km > 0
    return km / (minutes / 60) > limit


# ================================================================== task 2: Which tokens to revoke
# Write to_revoke(tokens, reset_at). tokens is a list of dicts with kind and issued. Return a list
# of kinds issued before reset_at, in the same order.
# Why it works: In practice, revoke them all and let the user sign in again.

def to_revoke(tokens, reset_at):
    return [t["kind"] for t in tokens if t["issued"] < reset_at]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Impossible travel", [('impossible(2400, 40)', True), ('impossible(300, 60)', False), ('impossible(5, 0)', True), ('impossible(0, 0)', False)]))
    results.append(check("Task 2: Which tokens to revoke", [('to_revoke([{"kind": "cookie", "issued": 1}, {"kind": "access", "issued": 9}], 5)', ['cookie']), ('to_revoke([], 5)', []), ('to_revoke([{"kind": "a", "issued": 1}, {"kind": "b", "issued": 2}], 3)', ['a', 'b'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
