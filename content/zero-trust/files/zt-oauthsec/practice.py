# 4.1 Securing OAuth: consent phishing, app governance and server hardening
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


# ================================================================== task 1: Flag a risky app
# Write flag(app, high). app has "verified" (bool), "scopes" (list) and "days" (since last use).
# Return a list in this order of the reasons that apply: "unverified", "high_scope" (any scope in
# the set high), "unused" (days over 90).
# Hint: Three if statements.

def flag(app, high):
    # your code here
    pass


# ================================================================== task 2: Who may consent?
# Write who(verified, scopes, low). Return "user" if the publisher is verified and every scope is in
# the set low. Otherwise return "admin".
# Hint: all() helps.

def who(verified, scopes, low):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Flag a risky app", [('flag({"verified": True, "scopes": ["User.Read"], "days": 3}, {"Mail.ReadWrite"})', []), ('flag({"verified": False, "scopes": ["Mail.ReadWrite"], "days": 120}, {"Mail.ReadWrite"})', ['unverified', 'high_scope', 'unused']), ('flag({"verified": True, "scopes": [], "days": 91}, set())', ['unused'])]))
    results.append(check("Task 2: Who may consent?", [('who(True, ["User.Read"], {"User.Read", "openid"})', 'user'), ('who(False, ["User.Read"], {"User.Read"})', 'admin'), ('who(True, ["User.Read", "Mail.Read"], {"User.Read"})', 'admin'), ('who(True, [], {"User.Read"})', 'user')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
