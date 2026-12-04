# 1.1 Thread groups: shape the crowd of virtual users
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


# ================================================================== task 1: Thread start times
# Write start_of(i, threads, ramp) that returns the start time in seconds of thread number i,
# counting from 1, rounded to 2 decimals.
# Why it works: This is why the last thread starts one gap before the end of the ramp-up.

def start_of(i, threads, ramp):
    return round((i - 1) * ramp / threads, 2)


# ================================================================== task 2: Stairs of the Concurrency Thread Group
# Write level(t, target, ramp, steps): the number of threads at second t. After the ramp-up it is
# the target. During it, stair k (from 0) lasts ramp / steps seconds and has target * (k + 1) //
# steps threads. steps is at least 1.
# Why it works: Compare with the throughput climbing in the real run.

def level(t, target, ramp, steps):
    if t >= ramp:
        return target
    k = int(t // (ramp / steps))
    return target * (k + 1) // steps


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Thread start times", [('start_of(10, 10, 100)', 90.0), ('start_of(1, 5, 50)', 0.0), ('start_of(3, 3, 1)', 0.67)]))
    results.append(check("Task 2: Stairs of the Concurrency Thread Group", [('level(0, 6, 6, 3)', 2), ('level(3, 6, 6, 3)', 4), ('level(7, 6, 6, 3)', 6), ('level(5, 12, 8, 4)', 9)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
