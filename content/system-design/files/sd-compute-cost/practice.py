# 7.7 Compute, autoscaling and cost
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


# ================================================================== task 1: Find the crossing point
# Write crossing(cost_per_million, container_month, at_once, seconds, minimum=2). It returns the
# smallest whole number of requests per second at which containers cost less than the function. A
# month has 730 hours. The function costs cost_per_million dollars for a million requests. A
# container costs container_month dollars and can work on at_once requests at the same time, and
# each request takes seconds. At least minimum containers must run. Try the rates from 1 to 10,000
# and return None if there is none.
# Hint: Little’s law gives the requests in work, and you divide them by what one container can hold.

from math import ceil

def crossing(cost_per_million, container_month, at_once, seconds, minimum=2):
    # your code here
    return None


# ================================================================== task 2: How many workers does the queue need
# Write workers(waiting, job_seconds, max_wait, now, lowest, highest). waiting is the number of jobs
# in the queue. A job takes job_seconds, and it may wait for at most max_wait seconds. now is the
# number of workers that run. Return how many workers should run. One worker may have max_wait ÷
# job_seconds jobs before him. Round up. Stay between lowest and highest. Go up at once, but go down
# by at most one worker for each call.
# Hint: Calculate the wish, slow it down on the way down, and apply the limits last.

from math import ceil

def workers(waiting, job_seconds, max_wait, now, lowest, highest):
    # your code here
    return now


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the crossing point", [('crossing(1.87, 36.04, 20, 0.1)', 15), ('crossing(16.87, 36.04, 20, 1.0)', 2), ('crossing(1.87, 36.04, 20, 0.1, 6)', 45), ('crossing(0.10, 36.04, 1, 0.1)', None)]))
    results.append(check("Task 2: How many workers does the queue need", [('workers(1500, 0.1, 10, 10, 2, 50)', 15), ('workers(0, 0.1, 10, 10, 2, 50)', 9), ('workers(90000, 0.1, 10, 10, 2, 50)', 50), ('workers(0, 0.1, 10, 2, 2, 50)', 2), ('workers(101, 1, 10, 3, 2, 50)', 11)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
