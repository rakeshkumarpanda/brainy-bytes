# 2.1 Logic controllers: model what real users do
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


# ================================================================== task 1: Throughput Controller decisions
# Write runs(iterations, percent). Return a list of True or False, one per iteration, using the
# JMeter rule: in iteration i (from 1) run when (100 * runs_so_far + 50) / i is less than percent.
# Why it works: Adding 50 makes the controller wait half a step before its first run, so the share
# stays centred on the percent.

def runs(iterations, percent):
    out, done = [], 0
    for i in range(1, iterations + 1):
        go = (100 * done + 50) / i < percent
        done += go
        out.append(go)
    return out


# ================================================================== task 2: Count journey samples
# Write samples(users, loops, inner) for a plan with a Once Only login, two Browse samplers and a
# Loop Controller of inner product detail samplers per iteration. Return the total samplers (no
# transaction samples).
# Why it works: Check this number against the results after a run.

def samples(users, loops, inner):
    return users + users * loops * (2 + inner)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Throughput Controller decisions", [('runs(4, 50)', [False, True, False, True]), ('runs(3, 100)', [True, True, True]), ('runs(3, 0)', [False, False, False]), ('runs(5, 20)', [False, False, True, False, False])]))
    results.append(check("Task 2: Count journey samples", [('samples(4, 3, 2)', 52), ('samples(1, 1, 0)', 3), ('samples(10, 5, 1)', 160)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
