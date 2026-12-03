# 2.2 The performance testing life cycle: targets to report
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


# ================================================================== task 1: Pass or fail against targets
# Write verdict(p95, err, p95_max, err_max) that returns "PASS" if p95 is at most p95_max and err is
# at most err_max, else "FAIL".
# Why it works: Automated pass or fail checks like this become performance gates in CI.

def verdict(p95, err, p95_max, err_max):
    return "PASS" if p95 <= p95_max and err <= err_max else "FAIL"


# ================================================================== task 2: Workload mix from logs
# Write mix(counts). counts maps a page name to how many requests it had. Return a dictionary from
# page name to its share in percent, rounded to 1 decimal.
# Why it works: The mix decides how many threads run each journey.

def mix(counts):
    total = sum(counts.values())
    return {k: round(100 * v / total, 1) for k, v in counts.items()}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pass or fail against targets", [('verdict(870, 0.4, 1000, 1.0)', 'PASS'), ('verdict(1200, 0.4, 1000, 1.0)', 'FAIL'), ('verdict(900, 2.0, 1000, 1.0)', 'FAIL'), ('verdict(1000, 1.0, 1000, 1.0)', 'PASS')]))
    results.append(check("Task 2: Workload mix from logs", [('mix({"a": 1, "b": 3})', {'a': 25.0, 'b': 75.0}), ('mix({"home": 2, "buy": 1, "search": 1})', {'home': 50.0, 'buy': 25.0, 'search': 25.0}), ('mix({"x": 1, "y": 2})', {'x': 33.3, 'y': 66.7})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
