# 1.1 Access control and IDOR defence (OWASP A01:2025, with SSRF)
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: A deny by default policy
# Write can(user, action, obj, allow). user is None or a dict with name, role and tenant. allow maps
# actions to sets of roles. Return True only if user is not None, the role is in allow for this
# action (unknown actions refuse), the tenants match, and either the role is not "customer" or the
# owner equals the user’s name.
# Hint: Check each condition in order and return False as soon as one fails. Use allow.get(action,
# set()) so unknown actions refuse.

def can(user, action, obj, allow):
    # your code here
    pass


# ================================================================== task 2: An enumeration detector
# Write suspects(log, limit). log is a list of (user, object_id, status). Return the sorted list of
# users who were refused (status 403 or 404) on more than limit different object IDs.
# Hint: Use a set per user so repeated requests for the same ID count once.

def suspects(log, limit):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A deny by default policy", [('can({"name": "a", "role": "customer", "tenant": "t"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', True), ('can({"name": "b", "role": "customer", "tenant": "t"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False), ('can({"name": "s", "role": "admin", "tenant": "u"}, "view", {"owner": "a", "tenant": "t"}, {"view": {"admin"}})', False), ('can(None, "view", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False), ('can({"name": "a", "role": "customer", "tenant": "t"}, "refund", {"owner": "a", "tenant": "t"}, {"view": {"customer"}})', False)]))
    results.append(check("Task 2: An enumeration detector", [('suspects([("r", 1, 404), ("r", 2, 404), ("r", 3, 403), ("a", 1, 200)], 2)', ['r']), ('suspects([("r", 1, 404), ("r", 1, 404), ("r", 1, 404)], 2)', []), ('suspects([], 1)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
