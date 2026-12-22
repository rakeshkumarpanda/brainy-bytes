# 3.3 System design for FDEs
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Peak requests per second
# Write peak_rps(users, asks_per_day, busy_hours, peak_factor). users is the number of active users.
# Work out the requests per day, spread them over the busy hours to get the average per second,
# multiply by the peak factor and return the result rounded to 2 decimals.
# Why it works: Peak per second is the first number every design review asks for.

def peak_rps(users, asks_per_day, busy_hours, peak_factor):
    per_day = users * asks_per_day
    average = per_day / (busy_hours * 3600)
    return round(average * peak_factor, 2)


# ================================================================== task 2: Simulate the waiting line
# Write waiting(arrivals, workers, service_s). arrivals is a list with the number of requests
# arriving in each second. Capacity is workers divided by service_s, the requests finished per
# second. Start with nobody waiting. Each second, served is the smaller of (waiting plus arrivals)
# and capacity, and waiting becomes waiting plus arrivals minus served. Return the list of waiting
# numbers after each second, each rounded to 1 decimal.
# Why it works: A few lines of simulation show whether a rush drains or grows before you buy
# servers.

def waiting(arrivals, workers, service_s):
    capacity = workers / service_s
    line = 0.0
    out = []
    for arrive in arrivals:
        served = min(line + arrive, capacity)
        line = line + arrive - served
        out.append(round(line, 1))
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Peak requests per second", [('peak_rps(800, 12, 8, 3)', 1.0), ('peak_rps(3600, 8, 8, 2)', 2.0), ('peak_rps(1000, 10, 10, 4)', 1.11), ('peak_rps(500, 6, 5, 1)', 0.17)]))
    results.append(check("Task 2: Simulate the waiting line", [('waiting([6, 12, 12, 12, 6, 6], 4, 0.5)', [0.0, 4.0, 8.0, 12.0, 10.0, 8.0]), ('waiting([3, 3], 2, 1)', [1.0, 2.0]), ('waiting([10], 5, 0.5)', [0.0]), ('waiting([5, 0, 0], 1, 0.5)', [3.0, 1.0, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
