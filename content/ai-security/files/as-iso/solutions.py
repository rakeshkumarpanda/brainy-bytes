# 1.3 ISO/IEC 42001 and the AI standards family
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


# ================================================================== task 1: Check a Statement of Applicability
# Write soa_problems(rows). rows is a list of (control, applied, reason). Return the list of
# controls that are not applied and have an empty reason, in the original order.
# Why it works: Auditors ask for every exclusion reason.

def soa_problems(rows):
    return [c for c, applied, reason in rows if not applied and not reason.strip()]


# ================================================================== task 2: Can a certificate be issued?
# Write can_certify(findings, internal_audit, management_review). findings is a list of "major" or
# "minor". Return True only if there are no majors and both other flags are True.
# Why it works: Minors still need a corrective action plan.

def can_certify(findings, internal_audit, management_review):
    return "major" not in findings and internal_audit and management_review


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a Statement of Applicability", [('soa_problems([("A", True, ""), ("B", False, ""), ("C", False, "n/a")])', ['B']), ('soa_problems([])', []), ('soa_problems([("X", False, " ")])', ['X'])]))
    results.append(check("Task 2: Can a certificate be issued?", [('can_certify(["minor", "minor"], True, True)', True), ('can_certify(["major"], True, True)', False), ('can_certify([], True, False)', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
