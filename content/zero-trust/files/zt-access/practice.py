# 1.1 Access control models: RBAC, ABAC, ReBAC, policies as code and just in time access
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


# ================================================================== task 1: An RBAC check
# Write allowed(roles_of_user, perms_of_role, perm). roles_of_user is a list of role names,
# perms_of_role a dict from role to a list of permissions. Return True if any role has perm.
# Hint: any() over roles.

def allowed(roles_of_user, perms_of_role, perm):
    # your code here
    pass


# ================================================================== task 2: An ABAC rule
# Write decide(user, res, ctx). Deny if ctx["mfa"] is False. Permit if user["dept"] equals
# res["dept"] or res["label"] is "public". Otherwise deny. Return "permit" or "deny".
# Hint: Context first, then rules, then default deny.

def decide(user, res, ctx):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: An RBAC check", [('allowed(["teacher"], {"teacher": ["grade", "read"]}, "grade")', True), ('allowed(["pupil"], {"pupil": ["read"]}, "grade")', False), ('allowed([], {}, "read")', False), ('allowed(["x", "y"], {"x": [], "y": ["read"]}, "read")', True)]))
    results.append(check("Task 2: An ABAC rule", [('decide({"dept": "a"}, {"dept": "a", "label": "x"}, {"mfa": True})', 'permit'), ('decide({"dept": "a"}, {"dept": "b", "label": "public"}, {"mfa": True})', 'permit'), ('decide({"dept": "a"}, {"dept": "b", "label": "x"}, {"mfa": True})', 'deny'), ('decide({"dept": "a"}, {"dept": "a", "label": "x"}, {"mfa": False})', 'deny')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
