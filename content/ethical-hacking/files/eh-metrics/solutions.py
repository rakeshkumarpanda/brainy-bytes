# 2.2 Security metrics and reporting: good measures, risk in money and board reports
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


# ================================================================== task 1: A RAG status function
# Write rag(value, target, higher_is_better). Compute the gap (target minus value when higher is
# better, otherwise value minus target). Return "GREEN" if the gap is 0 or less, "AMBER" if it is at
# most 10% of the target, otherwise "RED".
# Why it works: Simple, consistent colours make scorecards readable at a glance.

def rag(value, target, higher_is_better):
    gap = (target - value) if higher_is_better else (value - target)
    if gap <= 0: return "GREEN"
    if gap <= 0.1 * target: return "AMBER"
    return "RED"


# ================================================================== task 2: An ALE calculator
# Write worth_it(sle, aro_before, aro_after, cost) that returns the yearly net benefit, which is the
# ALE reduction minus the control cost, rounded to a whole number.
# Why it works: A positive number means the control pays for itself on these estimates.

def worth_it(sle, aro_before, aro_after, cost):
    return round(sle * aro_before - sle * aro_after - cost)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A RAG status function", [('rag(100, 95, True)', 'GREEN'), ('rag(91, 95, True)', 'AMBER'), ('rag(80, 95, True)', 'RED'), ('rag(6, 4, False)', 'RED'), ('rag(4, 4, False)', 'GREEN')]))
    results.append(check("Task 2: An ALE calculator", [('worth_it(400000, 0.2, 0.05, 30000)', 30000), ('worth_it(100000, 0.1, 0.1, 5000)', -5000), ('worth_it(50000, 1, 0.5, 10000)', 15000)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
