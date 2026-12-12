# 2.1 Microsoft Entra ID and Azure RBAC: roles, scopes, Conditional Access and PIM
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Scope inheritance
# Write reaches(scope, resource). Compare both paths case insensitively, split on "/". Return True
# if the scope path is a prefix of the resource path, part by part.
# Hint: Compare lists, not strings.

def reaches(scope, resource):
    # your code here
    pass


# ================================================================== task 2: A Conditional Access rule
# Write ca(role, risk, compliant). Return "block" if risk is "high" and compliant is False. Return
# "phishing resistant MFA" if role is "admin". Return "MFA" if risk is "medium" or "high". Otherwise
# "grant".
# Hint: Strongest rule first.

def ca(role, risk, compliant):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Scope inheritance", [('reaches("/subscriptions/1", "/subscriptions/1/resourceGroups/a")', True), ('reaches("/subscriptions/1/resourceGroups/a", "/subscriptions/1/resourceGroups/ab")', False), ('reaches("/Subscriptions/1", "/subscriptions/1")', True), ('reaches("/subscriptions/1/resourceGroups/a", "/subscriptions/1")', False)]))
    results.append(check("Task 2: A Conditional Access rule", [('ca("user", "low", True)', 'grant'), ('ca("admin", "low", True)', 'phishing resistant MFA'), ('ca("user", "high", False)', 'block'), ('ca("user", "medium", False)', 'MFA')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
