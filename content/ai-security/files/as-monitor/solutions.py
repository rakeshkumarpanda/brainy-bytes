# 2.1 Monitoring and AI incident response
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


# ================================================================== task 1: Classify drift
# Write drift_level(psi). Return "stable" below 0.1, "some shift" from 0.1 up to 0.25, and "major
# shift" above 0.25.
# Why it works: Thresholds are rules of thumb. Set your own from history.

def drift_level(psi):
    if psi < 0.1:
        return "stable"
    return "some shift" if psi <= 0.25 else "major shift"


# ================================================================== task 2: Alert days
# Write alert_days(rates, base_days, factor). The baseline is the average of the first base_days
# values. Return the 1 based day numbers after the baseline period where the rate is above factor
# times the baseline.
# Why it works: Real systems also use seasonality and minimum volumes.

def alert_days(rates, base_days, factor):
    base = sum(rates[:base_days]) / base_days
    return [i + 1 for i in range(base_days, len(rates)) if rates[i] > factor * base]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Classify drift", [('drift_level(0.05)', 'stable'), ('drift_level(0.2)', 'some shift'), ('drift_level(0.3)', 'major shift'), ('drift_level(0.25)', 'some shift')]))
    results.append(check("Task 2: Alert days", [('alert_days([1, 1, 1, 1, 3], 4, 2)', [5]), ('alert_days([2, 2, 2, 3], 3, 2)', []), ('alert_days([1, 1, 5, 0, 9], 2, 2)', [3, 5])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
