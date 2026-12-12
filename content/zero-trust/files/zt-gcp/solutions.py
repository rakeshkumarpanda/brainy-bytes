# 2.2 Google Cloud IAM: hierarchy, roles, deny policies and service accounts
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Effective access with deny
# Write can(perm, allowed, denied). allowed and denied are sets of permissions gathered from the
# whole path. Return "deny" if perm is in denied, "allow" if in allowed, else "deny".
# Why it works: Google Cloud evaluates deny policies before allow policies.

def can(perm, allowed, denied):
    if perm in denied:
        return "deny"
    return "allow" if perm in allowed else "deny"


# ================================================================== task 2: Find risky bindings
# Write risky(bindings). bindings is a list of (member, role) pairs. Return a sorted list of members
# who hold "roles/owner" or "roles/editor". Return each member once.
# Why it works: Basic roles are the first thing an IAM review removes.

def risky(bindings):
    out = set()
    for member, role in bindings:
        if role in ("roles/owner", "roles/editor"):
            out.add(member)
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Effective access with deny", [('can("a", {"a"}, set())', 'allow'), ('can("a", {"a"}, {"a"})', 'deny'), ('can("b", {"a"}, set())', 'deny')]))
    results.append(check("Task 2: Find risky bindings", [('risky([("group:dev", "roles/editor"), ("user:ana", "roles/viewer")])', ['group:dev']), ('risky([("user:ben", "roles/owner"), ("user:ben", "roles/editor")])', ['user:ben']), ('risky([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
