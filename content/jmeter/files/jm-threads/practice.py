# 1.1 Thread groups: shape the crowd of virtual users
# Practice tasks. Fill in each function, then run this file.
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
# Hint: Thread 1 starts at 0.

def start_of(i, threads, ramp):
    # your code here
    pass


# ================================================================== task 2: Stairs of the Concurrency Thread Group
# Write level(t, target, ramp, steps): the number of threads at second t. After the ramp-up it is
# the target. During it, stair k (from 0) lasts ramp / steps seconds and has target * (k + 1) //
# steps threads. steps is at least 1.
# Hint: Find the stair first, then the level.

def level(t, target, ramp, steps):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Thread start times", [('start_of(10, 10, 100)', 90.0), ('start_of(1, 5, 50)', 0.0), ('start_of(3, 3, 1)', 0.67)]))
    results.append(check("Task 2: Stairs of the Concurrency Thread Group", [('level(0, 6, 6, 3)', 2), ('level(3, 6, 6, 3)', 4), ('level(7, 6, 6, 3)', 6), ('level(5, 12, 8, 4)', 9)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
