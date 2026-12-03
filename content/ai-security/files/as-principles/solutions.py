# 2.1 Responsible AI principles: from values to checks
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


# ================================================================== task 1: List the gaps
# Write gaps(required, evidence). required is a list of names and evidence is a dict from name to
# text. Return the required names with no evidence, in order.
# Why it works: Gap lists are the start of every audit.

def gaps(required, evidence):
    return [r for r in required if r not in evidence]


# ================================================================== task 2: Check a fairness and retention policy
# Write policy_fails(gap, keep_days, max_gap, max_days). Return a list of the failed rule names in
# this order: "fairness" if gap is not below max_gap, "retention" if keep_days is above max_days.
# Why it works: Measurable rules make principles testable.

def policy_fails(gap, keep_days, max_gap, max_days):
    out = []
    if not gap < max_gap:
        out.append("fairness")
    if keep_days > max_days:
        out.append("retention")
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: List the gaps", [('gaps(["a", "b", "c"], {"b": "x"})', ['a', 'c']), ('gaps(["a"], {"a": "y"})', []), ('gaps([], {})', [])]))
    results.append(check("Task 2: Check a fairness and retention policy", [('policy_fails(7.5, 365, 5, 90)', ['fairness', 'retention']), ('policy_fails(2, 30, 5, 90)', []), ('policy_fails(5, 90, 5, 90)', ['fairness'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
