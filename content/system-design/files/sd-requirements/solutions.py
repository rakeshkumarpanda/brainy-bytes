# 1.4 Requirements, availability and scalability
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Availability of a chain with copies
# Write chain(parts). parts is a list of pairs (a, copies), where a is the availability of one copy
# as a number from 0 to 1. A part works when at least one of its copies works, and copies fail
# independently. The chain works when every part works. Return the availability of the chain rounded
# to 6 decimals. An empty chain returns 1.0.
# Why it works: The third test shows why the weakest part matters most. The doubled part is nearly
# perfect, and the chain is still only as good as the single part with 0.9. A common mistake is to
# multiply by a for every copy, which treats copies as parts in a row and makes each additional copy
# harmful.

def chain(parts):
    total = 1.0
    for a, copies in parts:
        total *= 1 - (1 - a) ** copies
    return round(total, 6)


# ================================================================== task 2: What is left of the error budget
# Write budget_left(slo, days). slo is the target as a number, for example 0.999. days is a list of
# (total, bad) requests per day. The budget is (1 − slo) × the sum of all totals. Return the share
# of the budget that is left, rounded to 3 decimals. The result is negative when the budget is
# overspent. If there were no requests, return 1.0.
# Why it works: In the second test one request may fail and three did, so the budget is overspent
# twice over. Do not compute a share for each day and average them. A quiet Sunday would then count
# as much as a busy Monday, the same mistake as averaging percentiles.

def budget_left(slo, days):
    total = sum(t for t, _ in days)
    bad = sum(b for _, b in days)
    if total == 0:
        return 1.0
    budget = (1 - slo) * total
    return round((budget - bad) / budget, 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Availability of a chain with copies", [('chain([(0.999, 1), (0.999, 1), (0.999, 1)])', 0.997003), ('chain([(0.99, 2)])', 0.9999), ('chain([(0.999, 2), (0.9, 1)])', 0.899999), ('chain([])', 1.0)]))
    results.append(check("Task 2: What is left of the error budget", [('budget_left(0.999, [(1000000, 300), (1000000, 200)])', 0.75), ('budget_left(0.999, [(1000, 3)])', -2.0), ('budget_left(0.99, [(500, 0), (500, 5)])', 0.5), ('budget_left(0.999, [])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
