# 1.2 Graders and LLM judges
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


# ================================================================== task 1: Grade a refund outcome
# Write grade_refund(refunds, order, amount). refunds is a list of dicts with "order" and "amount".
# Return "pass" if exactly one refund matches both order and amount and there are no other refunds
# for that order, otherwise "fail".
# Why it works: A double refund is a failure too. Good outcome checks look for extra side effects.

def grade_refund(refunds, order, amount):
    mine = [r for r in refunds if r["order"] == order]
    return "pass" if len(mine) == 1 and mine[0]["amount"] == amount else "fail"


# ================================================================== task 2: Cohen’s kappa
# Write kappa_of(a, b). a and b are equal length lists of "pass" or "fail". Return Cohen’s kappa
# rounded to 2 decimals. If chance agreement is 1, return 1.0.
# Why it works: Kappa tells you whether a judge’s agreement with people means anything.

def kappa_of(a, b):
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b)) / n
    pa = a.count("pass") / n
    pb = b.count("pass") / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    if chance == 1:
        return 1.0
    return round((agree - chance) / (1 - chance), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Grade a refund outcome", [('grade_refund([{"order": 4521, "amount": 2400}], 4521, 2400)', 'pass'), ('grade_refund([], 4521, 2400)', 'fail'), ('grade_refund([{"order": 4521, "amount": 2400}, {"order": 4521, "amount": 2400}], 4521, 2400)', 'fail'), ('grade_refund([{"order": 4521, "amount": 1200}], 4521, 2400)', 'fail'), ('grade_refund([{"order": 1, "amount": 5}, {"order": 4521, "amount": 2400}], 4521, 2400)', 'pass')]))
    results.append(check("Task 2: Cohen’s kappa", [('kappa_of(["pass", "fail", "pass", "fail"], ["pass", "fail", "pass", "fail"])', 1.0), ('kappa_of(["pass", "pass", "fail", "fail"], ["pass", "fail", "pass", "fail"])', 0.0), ('kappa_of(["pass", "pass"], ["pass", "pass"])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
