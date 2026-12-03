# 1.1 What performance testing is and why it matters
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


# ================================================================== task 1: Server capacity
# Write capacity(workers, work_ms) that returns how many requests per second a server can serve:
# workers times 1000 divided by work_ms.
# Why it works: Capacity tells you the load at which a waiting line starts to build.

def capacity(workers, work_ms):
    return workers * 1000 / work_ms


# ================================================================== task 2: Watch the waiting line grow
# Write backlog(arrivals, cap). arrivals is a list of how many requests arrive each second and cap
# is how many the server finishes per second. Start with an empty line. Each second add the
# arrivals, then take away up to cap. Return the list of line lengths after each second.
# Why it works: A growing line means growing response times, which is the first sign of overload.

def backlog(arrivals, cap):
    line, out = 0, []
    for a in arrivals:
        line = max(0, line + a - cap)
        out.append(line)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Server capacity", [('capacity(8, 40)', 200.0), ('capacity(1, 1000)', 1.0), ('capacity(16, 20)', 800.0)]))
    results.append(check("Task 2: Watch the waiting line grow", [('backlog([300, 300, 100], 200)', [100, 200, 100]), ('backlog([50, 50], 200)', [0, 0]), ('backlog([], 10)', []), ('backlog([10, 30, 0, 0], 10)', [0, 20, 10, 0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
