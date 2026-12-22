# 1.5 Saying no, negotiation and expectations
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


# ================================================================== task 1: How much over capacity
# Write overload(days_left, tasks). tasks is a list of (name, days) pairs. Return how many days the
# total work exceeds days_left, or 0 when it fits.
# Why it works: Naming the overload in days turns a feeling of too much into a number the sponsor
# can decide on.

def overload(days_left, tasks):
    total = sum(days for _, days in tasks)
    return max(0, total - days_left)


# ================================================================== task 2: Choose the response
# Write reply(in_scope, days, general, theirs, policy). Check in this order. If policy is True
# return "escalate". If in_scope is True and days is 2 or less return "yes". If theirs is True
# (their own team should own it) return "no and guide". If general is True (it helps other
# customers) return "change request". Otherwise return "no and log".
# Why it works: Writing the triage down means every FDE on the account answers the same ask the same
# way.

def reply(in_scope, days, general, theirs, policy):
    if policy:
        return "escalate"
    if in_scope and days <= 2:
        return "yes"
    if theirs:
        return "no and guide"
    if general:
        return "change request"
    return "no and log"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: How much over capacity", [('overload(9, [("forecast", 7), ("portal", 6)])', 4), ('overload(10, [("forecast", 7)])', 0), ('overload(5, [])', 0), ('overload(3, [("a", 2), ("b", 2), ("c", 2)])', 3)]))
    results.append(check("Task 2: Choose the response", [('reply(True, 1, True, False, False)', 'yes'), ('reply(False, 2, False, True, False)', 'no and guide'), ('reply(False, 6, True, False, False)', 'change request'), ('reply(True, 1, False, False, True)', 'escalate'), ('reply(False, 3, False, False, False)', 'no and log'), ('reply(True, 5, True, False, False)', 'change request')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
