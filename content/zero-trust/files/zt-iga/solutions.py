# 3.2 Identity governance: joiners, movers, leavers, SCIM and access reviews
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


# ================================================================== task 1: Find privilege creep
# Write extra(holds, needs) for two sets. Return a sorted list of what is held but not needed.
# Why it works: This one line is the heart of every access review.

def extra(holds, needs):
    return sorted(holds - needs)


# ================================================================== task 2: Separation of duties
# Write conflicts(perms, rules). perms is a set of a person’s permissions, rules a list of (a, b)
# pairs that must not be held together. Return the list of pairs (as given) where both are in perms.
# Why it works: Run this when roles are assigned, not only at review time.

def conflicts(perms, rules):
    return [(a, b) for a, b in rules if a in perms and b in perms]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find privilege creep", [('extra({"a", "b", "c"}, {"a", "b"})', ['c']), ('extra({"a"}, {"a", "b"})', []), ('extra(set(), set())', [])]))
    results.append(check("Task 2: Separation of duties", [('conflicts({"create_supplier", "approve_payment"}, [("create_supplier", "approve_payment")])', [('create_supplier', 'approve_payment')]), ('conflicts({"create_supplier"}, [("create_supplier", "approve_payment")])', []), ('conflicts({"a", "b", "c"}, [("a", "b"), ("b", "c"), ("a", "d")])', [('a', 'b'), ('b', 'c')])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
