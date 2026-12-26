# 7.2 SLOs, incidents and postmortems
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


# ================================================================== task 1: Does it ring?
# Write rings(errors, slo, long, short, limit). errors is a list with the share of failures (0 to 1)
# of each minute, the last entry is now. slo is a number such as 0.999. long and short are window
# lengths in minutes. Return True if the average burn rate over the last long minutes and also over
# the last short minutes is at least limit. Minutes before the beginning of the list count as free
# of failures, so always divide by the full window. Allow a tolerance of 1e-9.
# Hint: Write a small function for the burn rate over one window and call it twice.

def rings(errors, slo, long, short, limit):
    # your code here
    return None


# ================================================================== task 2: Refuse the old plan
# Write apply(writes). writes is a list of tuples (plan, action) in the order in which they reach
# the store. The action "set" wants to make this plan the active one. It is allowed only if the
# number is larger than the active number (which starts at 0). The action "clean" wants to delete
# all plans with a smaller number than this plan, but never the active one. Return a tuple (active,
# deleted), where deleted is the sorted list of the plans that were deleted. A plan exists from the
# moment it was mentioned in a set, also if the set was refused.
# Hint: Compare in the same step in which you write, and leave the active plan out when you clean
# up.

def apply(writes):
    # your code here
    return 0, []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Does it ring?", [('rings([0.0] * 50 + [1.0] * 10, 0.999, 60, 5, 14.4)', True), ('rings([1.0] * 10 + [0.0] * 5, 0.999, 60, 5, 14.4)', False), ('rings([0.02] * 30, 0.999, 60, 5, 14.4)', False), ('rings([0.02] * 44, 0.999, 60, 5, 14.4)', True), ('rings([0.02] * 60, 0.99, 60, 5, 14.4)', False)]))
    results.append(check("Task 2: Refuse the old plan", [("apply([(1, 'set'), (4, 'set'), (2, 'set'), (4, 'clean')])", (4, [1, 2])), ("apply([(1, 'set'), (3, 'clean')])", (1, [])), ("apply([(2, 'set'), (1, 'set')])", (2, [])), ('apply([])', (0, [])), ("apply([(1, 'set'), (2, 'set'), (3, 'set'), (3, 'clean'), (5, 'set'), (5, 'clean')])", (5, [1, 2, 3]))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
