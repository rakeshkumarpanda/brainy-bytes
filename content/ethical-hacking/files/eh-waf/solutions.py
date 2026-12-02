# 3.3 WAF, rate limits and application monitoring: the OWASP Core Rule Set in practice
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: Anomaly score calculator
# Write decide(matches, paranoia, limit=5). matches is a list of (level, points) for rules that
# matched. Add the points of rules whose level is at most paranoia. Return "block" if the total is
# at least limit, else "pass".
# Why it works: This is the heart of anomaly scoring.

def decide(matches, paranoia, limit=5):
    total = sum(pts for level, pts in matches if level <= paranoia)
    return "block" if total >= limit else "pass"


# ================================================================== task 2: A token bucket
# Write allowed(times, rate, burst). times is a sorted list of request times in seconds. The bucket
# starts full with burst tokens at time 0, refills rate tokens per second up to burst, and each
# allowed request uses one token. Return how many requests are allowed.
# Why it works: Nginx, API gateways and CDNs all use ideas like this.

def allowed(times, rate, burst):
    tokens, last, ok = burst, 0.0, 0
    for t in times:
        tokens = min(burst, tokens + (t - last) * rate)
        last = t
        if tokens >= 1:
            tokens -= 1
            ok += 1
    return ok


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Anomaly score calculator", [('decide([(1, 5)], 1)', 'block'), ('decide([(2, 3), (3, 2)], 2)', 'pass'), ('decide([(2, 3), (3, 2)], 3)', 'block'), ('decide([], 4)', 'pass')]))
    results.append(check("Task 2: A token bucket", [('allowed([0, 0, 0], 1, 2)', 2), ('allowed([0, 0, 1, 2], 1, 1)', 3), ('allowed([], 5, 5)', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
