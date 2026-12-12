# 3.2 Identity proofing and account recovery: IAL levels, deepfakes and the help desk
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


# ================================================================== task 1: One time recovery codes
# Write use(stored, code). stored is a set of SHA-256 hex hashes. Hash code (after strip and upper),
# and if it is in stored, remove it and return True. Otherwise return False.
# Why it works: Removing the hash is what makes each code single use.

import hashlib

def use(stored, code):
    key = hashlib.sha256(code.strip().upper().encode()).hexdigest()
    if key in stored:
        stored.remove(key)
        return True
    return False


# ================================================================== task 2: Help desk decision
# Write decide(admin, phone_change, callback_ok). Return "video and manager" if admin is True or
# callback_ok is False. Else return "call back" if phone_change is True. Else "self service".
# Why it works: Write these rules into help desk scripts and contracts.

def decide(admin, phone_change, callback_ok):
    if admin or not callback_ok:
        return "video and manager"
    if phone_change:
        return "call back"
    return "self service"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: One time recovery codes", [('use({hashlib.sha256(b"AB12").hexdigest()}, " ab12 ")', True), ('use({hashlib.sha256(b"AB12").hexdigest()}, "ZZ99")', False), ('(lambda s: (use(s, "AB12"), use(s, "AB12")))({hashlib.sha256(b"AB12").hexdigest()})', (True, False))]))
    results.append(check("Task 2: Help desk decision", [('decide(True, False, True)', 'video and manager'), ('decide(False, True, True)', 'call back'), ('decide(False, False, True)', 'self service'), ('decide(False, True, False)', 'video and manager')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
