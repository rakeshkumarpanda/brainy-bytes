# 2.6 Rate limiting and load shedding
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


# ================================================================== task 1: Write GCRA with a waiting time
# Write gcra(times, step, size). times is a list of arrival times in milliseconds, in order, for one
# customer. step is the time between two requests at the allowed rate, and size is how many may come
# at once. Return a list with one number for each request: 0 if it is allowed, or the milliseconds
# to wait if it is refused. A refused request changes nothing.
# Why it works: The first test is the example that we did by hand, so you can compare each step. If
# you forget the max, a customer who was away for an hour has saved up an hour of requests, and the
# size means nothing any more. If a refused request also moves due forward, an impatient customer is
# never let in again.

def gcra(times, step, size):
    due = 0
    tolerance = (size - 1) * step
    out = []
    for now in times:
        start = max(due, now)
        ahead = start - now
        if ahead <= tolerance:
            due = start + step
            out.append(0)
        else:
            out.append(ahead - tolerance)
    return out


# ================================================================== task 2: Refuse the least important first
# Write shed(requests, capacity). requests is a list of pairs (class, cost) in the order of arrival.
# Class 0 is the most important. The server can spend capacity units. Go through the classes from
# the most to the least important, and inside a class in the order of arrival. Take a request if its
# cost still fits, and refuse it otherwise. Go on after a refusal, because a cheaper one may still
# fit. Return the list of the positions (starting with 0) that are answered, in increasing order.
# Why it works: In the third test the first request takes 8 of 10 units. The second one is as
# important, but it does not fit, and the cheap one of class 1 fills the rest. In a real server
# requests arrive one by one, and you cannot sort the future. There you keep a small reserve for
# class 0 and refuse the lower classes when the free part becomes smaller than that.

def shed(requests, capacity):
    order = sorted(range(len(requests)), key=lambda i: requests[i][0])
    taken = []
    for i in order:
        cost = requests[i][1]
        if cost <= capacity:
            capacity -= cost
            taken.append(i)
    return sorted(taken)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write GCRA with a waiting time", [('gcra([0, 0, 0, 0, 0, 1000, 2000], 2000, 4)', [0, 0, 0, 0, 2000, 1000, 0]), ('gcra([0, 100, 200], 200, 1)', [0, 100, 0]), ('gcra([0, 0, 0], 200, 2)', [0, 0, 200]), ('gcra([], 200, 2)', []), ('gcra([5000, 5000, 9000], 1000, 1)', [0, 1000, 0])]))
    results.append(check("Task 2: Refuse the least important first", [('shed([(1, 1), (0, 1), (2, 1), (0, 1)], 3)', [0, 1, 3]), ('shed([(2, 5), (1, 5), (0, 5)], 10)', [1, 2]), ('shed([(0, 8), (0, 5), (1, 2)], 10)', [0, 2]), ('shed([(0, 1)], 0)', []), ('shed([], 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
