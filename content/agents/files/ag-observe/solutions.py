# 2.1 Observability and tracing
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: A percentile
# Write percentile(values, p). Sort the values and return the one at index round(p / 100 times (n
# minus 1)). values is never empty.
# Why it works: p95 shows the slow runs that averages hide.

def percentile(values, p):
    v = sorted(values)
    return v[round(p / 100 * (len(v) - 1))]


# ================================================================== task 2: Alerts from a run
# Write run_alerts(run, limits). run and limits are dicts with "secs", "tokens" and "steps". run
# also has "errors". Return a list of the words "slow", "costly", "loop" and "errors", in that
# order, for each limit exceeded (strictly greater) and for errors above 0.
# Why it works: Simple alerts on traces catch loops and cost spikes early.

def run_alerts(run, limits):
    out = []
    if run["secs"] > limits["secs"]:
        out.append("slow")
    if run["tokens"] > limits["tokens"]:
        out.append("costly")
    if run["steps"] > limits["steps"]:
        out.append("loop")
    if run["errors"] > 0:
        out.append("errors")
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A percentile", [('percentile([5, 1, 3, 2, 4], 50)', 3), ('percentile([4.1, 5.0, 30.0, 3.8], 100)', 30.0), ('percentile([7], 95)', 7)]))
    results.append(check("Task 2: Alerts from a run", [('run_alerts({"secs": 5, "tokens": 9000, "steps": 6, "errors": 0}, {"secs": 20, "tokens": 30000, "steps": 25})', []), ('run_alerts({"secs": 30, "tokens": 40000, "steps": 41, "errors": 2}, {"secs": 20, "tokens": 30000, "steps": 25})', ['slow', 'costly', 'loop', 'errors']), ('run_alerts({"secs": 20, "tokens": 30001, "steps": 25, "errors": 0}, {"secs": 20, "tokens": 30000, "steps": 25})', ['costly'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
