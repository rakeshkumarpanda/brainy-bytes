# 2.1 Your first test plan: build it, debug it and run it for real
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


# ================================================================== task 1: How many samples?
# Write samples(threads, loops, samplers) that returns how many samples a simple plan makes.
# Why it works: Knowing the count lets you check the run finished completely.

def samples(threads, loops, samplers):
    return threads * loops * samplers


# ================================================================== task 2: When does each thread start?
# Write starts(threads, ramp) that returns a list of start times in seconds, one per thread: thread
# i (from 0) starts at i * ramp / threads, rounded to 2 decimals.
# Why it works: This is how JMeter spreads thread starts over the ramp-up period.

def starts(threads, ramp):
    return [round(i * ramp / threads, 2) for i in range(threads)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: How many samples?", [('samples(5, 2, 2)', 20), ('samples(1, 1, 1)', 1), ('samples(100, 10, 3)', 3000)]))
    results.append(check("Task 2: When does each thread start?", [('starts(5, 5)', [0.0, 1.0, 2.0, 3.0, 4.0]), ('starts(3, 1)', [0.0, 0.33, 0.67]), ('starts(2, 0)', [0.0, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
