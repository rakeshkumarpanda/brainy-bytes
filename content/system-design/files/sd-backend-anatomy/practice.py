# 6.6 Anatomy of a production service
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: In which order are the parts built
# Write build_order(needs). needs is a dict from the name of a part to the list of parts it needs.
# Parts that only appear in a list need nothing. Return a list with every part, each one after
# everything it needs. When several could come next, take the one that is first in the alphabet. If
# there is a circle, return None.
# Hint: Collect all names first. In each round look for the parts whose needs are all done.

def build_order(needs):
    # your code here
    return []


# ================================================================== task 2: What to answer to the doctor
# Write probe(kind, state) that returns 200 or 503. kind is "live" or "ready". state is a dict with
# the booleans started, stuck (the program hangs and only a restart helps), database (the database
# answers) and leaving (the pause after SIGTERM is over and the door is closed). The liveness answer
# may only depend on stuck. The readiness answer is 200 when the copy has started, is not stuck and
# is not leaving. The database must not change either answer, because it is shared by all copies.
# Hint: Write down for each fact whether it calls for a restart, for less traffic, or for nothing.

def probe(kind, state):
    # your code here
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: In which order are the parts built", [('build_order({"service": ["repo", "clock"], "repo": ["pool"], "pool": ["config"]})', ['clock', 'config', 'pool', 'repo', 'service']), ('build_order({"orders": ["invoices"], "invoices": ["orders"]})', None), ('build_order({"web": ["orders"], "admin": ["orders"], "orders": []})', ['orders', 'admin', 'web']), ('build_order({})', [])]))
    results.append(check("Task 2: What to answer to the doctor", [('probe("live", {"started": True, "stuck": False, "database": False, "leaving": False})', 200), ('probe("live", {"started": True, "stuck": True, "database": True, "leaving": False})', 503), ('probe("ready", {"started": False, "stuck": False, "database": True, "leaving": False})', 503), ('probe("ready", {"started": True, "stuck": False, "database": False, "leaving": False})', 200), ('probe("ready", {"started": True, "stuck": False, "database": True, "leaving": True})', 503)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
