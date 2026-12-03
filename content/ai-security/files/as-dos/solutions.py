# 2.3 Unbounded consumption: rate limits, quotas and budgets
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Simulate a token bucket
# Write bucket(times, size, rate). The bucket starts full at time 0. For each request time in order,
# refill by elapsed time times rate (never above size). If at least 1 token, take one and record
# "ok", else record "429". Return the list.
# Why it works: API gateways use this exact algorithm.

def bucket(times, size, rate):
    tokens, last, out = size, 0.0, []
    for t in times:
        tokens = min(size, tokens + (t - last) * rate)
        last = t
        if tokens >= 1:
            tokens -= 1
            out.append("ok")
        else:
            out.append("429")
    return out


# ================================================================== task 2: Estimate daily cost
# Write daily(requests, tin, tout, pin, pout). pin and pout are dollars per million tokens. Return
# the daily cost rounded to 2 decimals.
# Why it works: Cost models drive quota and budget choices.

def daily(requests, tin, tout, pin, pout):
    return round(requests * (tin * pin + tout * pout) / 1e6, 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Simulate a token bucket", [('bucket([0, 0, 0], 2, 1)', ['ok', 'ok', '429']), ('bucket([0, 0, 1], 2, 1)', ['ok', 'ok', 'ok']), ('bucket([], 1, 1)', [])]))
    results.append(check("Task 2: Estimate daily cost", [('daily(500, 8000, 1000, 3, 15)', 19.5), ('daily(0, 1, 1, 1, 1)', 0.0), ('daily(1, 1000000, 0, 3, 15)', 3.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
