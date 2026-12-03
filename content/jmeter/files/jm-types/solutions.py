# 1.2 Kinds of performance tests: load, stress, spike, soak and more
# Model solutions. Try practice.py first.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: Length of a step load
# Write total_minutes(steps). steps is a list of (users, minutes) pairs. Return the total minutes.
# Why it works: Knowing the length lets you book the test environment and warn the team.

def total_minutes(steps):
    return sum(m for u, m in steps)


# ================================================================== task 2: Is it leaking?
# Write leaking(mem). mem is a list of memory readings taken every hour of a soak test. Return True
# if every reading is higher than the one before it and the last is at least 20 percent above the
# first, else False.
# Why it works: A healthy service goes up and down as garbage is collected. Steady growth with no
# drops is the leak pattern.

def leaking(mem):
    rising = all(b > a for a, b in zip(mem, mem[1:]))
    return rising and mem[-1] >= mem[0] * 1.2


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Length of a step load", [('total_minutes([(100, 10), (150, 10)])', 20), ('total_minutes([])', 0), ('total_minutes([(5, 1), (50, 30), (5, 2)])', 33)]))
    results.append(check("Task 2: Is it leaking?", [('leaking([500, 550, 610, 650])', True), ('leaking([500, 520, 510, 530])', False), ('leaking([500, 501, 502])', False), ('leaking([100, 130])', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
