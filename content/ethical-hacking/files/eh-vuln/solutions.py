# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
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


# ================================================================== task 1: A CVSS rating function
# Write rating(score) that returns "none" for 0, "low" below 4.0, "medium" below 7.0, "high" below
# 9.0, otherwise "critical".
# Why it works: The band boundaries are a favourite exam question.

def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"


# ================================================================== task 2: A priority sorter
# Write priority(kev, epss, exposed, cvss) returning "P1" if kev and exposed, "P2" if kev, or epss
# at least 0.1 and exposed, "P3" if cvss at least 7.0, otherwise "P4".
# Why it works: This small function captures a whole risk based policy.

def priority(kev, epss, exposed, cvss):
    if kev and exposed: return "P1"
    if kev or (epss >= 0.1 and exposed): return "P2"
    if cvss >= 7.0: return "P3"
    return "P4"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A CVSS rating function", [('rating(0)', 'none'), ('rating(3.9)', 'low'), ('rating(4.0)', 'medium'), ('rating(8.9)', 'high'), ('rating(9.0)', 'critical')]))
    results.append(check("Task 2: A priority sorter", [('priority(True, 0.9, True, 8.8)', 'P1'), ('priority(True, 0.9, False, 8.8)', 'P2'), ('priority(False, 0.15, True, 4.3)', 'P2'), ('priority(False, 0.02, False, 9.8)', 'P3'), ('priority(False, 0.002, False, 5.3)', 'P4')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
