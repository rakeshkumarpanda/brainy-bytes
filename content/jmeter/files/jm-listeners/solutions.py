# 2.4 Listeners: read results and save them the right way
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


# ================================================================== task 1: An Aggregate Report row
# Write row(times, failed, seconds) that returns a dictionary with keys samples, avg (1 decimal),
# median, p90 (JMeter rank round(p × n), at least 1), error (percent, 2 decimals) and tput (per
# second, 1 decimal).
# Why it works: Exactly the columns you read after every test.

def row(times, failed, seconds):
    s = sorted(times)
    n = len(s)
    def line(p):
        return s[max(1, round(p / 100 * n)) - 1]
    return {"samples": n, "avg": round(sum(s) / n, 1), "median": line(50), "p90": line(90),
            "error": round(100 * failed / n, 2), "tput": round(n / seconds, 1)}


# ================================================================== task 2: Any percentile line
# Write pline(times, p) that returns the p percent line with the JMeter rank: sort, rank = round(p /
# 100 * n) but at least 1, return the value at that rank.
# Why it works: JMeter uses Math.round, which rounds halves up. The two can differ only when p × n
# ends in .5.

def pline(times, p):
    s = sorted(times)
    return s[max(1, round(p / 100 * len(s))) - 1]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: An Aggregate Report row", [('row([120, 95, 140, 110, 900, 130, 105, 160, 98, 115], 1, 5)', {'samples': 10, 'avg': 197.3, 'median': 115, 'p90': 160, 'error': 10.0, 'tput': 2.0})]))
    results.append(check("Task 2: Any percentile line", [('pline([5, 1, 3, 2, 4], 50)', 2), ('pline([10, 20, 30, 40], 90)', 40), ('pline([7], 99)', 7), ('pline([3, 1, 2], 1)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
