# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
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


# ================================================================== task 1: A manifest reviewer
# Write issues(m) where m is a dictionary with booleans debuggable, allowBackup and cleartext.
# Return a list with "debuggable", "backup" and "cleartext" for each one that is True, in that
# order.
# Why it works: Three settings, checked on every release, prevent a large share of mobile findings.

def issues(m):
    out = []
    if m["debuggable"]: out.append("debuggable")
    if m["allowBackup"]: out.append("backup")
    if m["cleartext"]: out.append("cleartext")
    return out


# ================================================================== task 2: A pin checker
# Write allowed(pins, presented, today, expiry). Dates are strings like "2026-12-02". If today is
# after expiry, return True (pins no longer apply, normal checks only). Otherwise return True only
# if presented is in pins.
# Why it works: The expiry stops an old app version from locking users out forever.

def allowed(pins, presented, today, expiry):
    if today > expiry:
        return True
    return presented in pins


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A manifest reviewer", [('issues({"debuggable": False, "allowBackup": False, "cleartext": False})', []), ('issues({"debuggable": True, "allowBackup": True, "cleartext": True})', ['debuggable', 'backup', 'cleartext']), ('issues({"debuggable": False, "allowBackup": True, "cleartext": False})', ['backup'])]))
    results.append(check("Task 2: A pin checker", [('allowed({"A", "B"}, "B", "2026-12-02", "2027-06-30")', True), ('allowed({"A", "B"}, "Z", "2026-12-02", "2027-06-30")', False), ('allowed({"A"}, "Z", "2027-07-01", "2027-06-30")', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
