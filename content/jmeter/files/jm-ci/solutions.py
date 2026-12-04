# 2.3 JMeter in CI/CD pipelines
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


# ================================================================== task 1: Write a gate
# Write gate(stats, max_error, p95). stats maps a label to a dictionary with errorPct and
# pct2ResTime. Return the sorted list of labels that break a goal.
# Why it works: Exit with 1 when the list is not empty.

def gate(stats, max_error, p95):
    return sorted(n for n, s in stats.items() if s["errorPct"] > max_error or s["pct2ResTime"] > p95)


# ================================================================== task 2: Find slowdowns
# Write slower(last, now, limit). Both map a label to a time in ms. Return the sorted labels whose
# time grew by more than limit percent. Skip labels missing from last.
# Why it works: New labels have no history yet.

def slower(last, now, limit):
    return sorted(n for n, t in now.items() if n in last and (t - last[n]) / last[n] * 100 > limit)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Write a gate", [('gate({"A": {"errorPct": 0, "pct2ResTime": 900}, "B": {"errorPct": 0.5, "pct2ResTime": 100}}, 1, 800)', ['A']), ('gate({}, 1, 800)', [])]))
    results.append(check("Task 2: Find slowdowns", [('slower({"A": 100, "B": 100}, {"A": 115, "B": 105, "C": 50}, 10)', ['A'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
