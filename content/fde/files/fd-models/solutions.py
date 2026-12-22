# 3.5 Model choice, cost and model change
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


# ================================================================== task 1: Price one task
# Write cost_per_task(tokens_in, tokens_out, cached_share, price). price is a dictionary with keys
# input, cached_input and output, each a price per million tokens. cached_share is the share of
# input tokens that are cached, from 0 to 1. Return the cost of one task rounded to 6 decimals.
# Why it works: Pricing the three token kinds separately is how you find that output, not input,
# drives the bill.

def cost_per_task(tokens_in, tokens_out, cached_share, price):
    cached = tokens_in * cached_share
    fresh = tokens_in - cached
    total = fresh * price["input"] + cached * price["cached_input"] + tokens_out * price["output"]
    return round(total / 1_000_000, 6)


# ================================================================== task 2: Migration gates
# Write gates(days_left, pass_rate, p95, cost_change, schema_fail). The runbook needs 45 days.
# Check, in this order: "time" fails when days_left is under 45, "quality" when pass_rate is under
# 0.88, "latency" when p95 is over 4.0, "cost" when cost_change is over 0.20 and "format" when
# schema_fail is over 0.01. Return the list of failing gate names in that order, or ["ready"] when
# none fail.
# Why it works: The same gates for every candidate make a model change a routine release instead of
# a debate.

def gates(days_left, pass_rate, p95, cost_change, schema_fail):
    failed = []
    if days_left < 45:
        failed.append("time")
    if pass_rate < 0.88:
        failed.append("quality")
    if p95 > 4.0:
        failed.append("latency")
    if cost_change > 0.20:
        failed.append("cost")
    if schema_fail > 0.01:
        failed.append("format")
    return failed or ["ready"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Price one task", [('cost_per_task(6000, 400, 0, {"input": 1.0, "cached_input": 0.1, "output": 5.0})', 0.008), ('cost_per_task(6000, 400, 4000 / 6000, {"input": 1.0, "cached_input": 0.1, "output": 5.0})', 0.0044), ('cost_per_task(1000, 1000, 0.5, {"input": 3.0, "cached_input": 0.3, "output": 15.0})', 0.01665)]))
    results.append(check("Task 2: Migration gates", [('gates(90, 0.92, 3.2, 0.0, 0.004)', ['ready']), ('gates(30, 0.92, 3.2, 0.0, 0.004)', ['time']), ('gates(75, 0.91, 3.0, 0.05, 0.035)', ['format']), ('gates(20, 0.80, 5.0, 0.5, 0.02)', ['time', 'quality', 'latency', 'cost', 'format'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
