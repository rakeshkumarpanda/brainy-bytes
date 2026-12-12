# 2.2 Passkeys: synced and device bound keys, autofill, hybrid sign in and rollout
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


# ================================================================== task 1: Synced or device bound
# Write kind(flags). Return "synced" if the BE bit (8) is set, otherwise "device bound".
# Why it works: The BE flag tells you the passkey may sync.

def kind(flags):
    return "synced" if flags & 8 else "device bound"


# ================================================================== task 2: Share of phishing resistant sign ins
# Write share(methods) for a list of sign in method names. Count "passkey" and "security_key" as
# phishing resistant. Return the percent as a whole number, rounded. Return 0 for an empty list.
# Why it works: This is the metric most passkey rollouts report each month.

def share(methods):
    if not methods:
        return 0
    good = sum(1 for m in methods if m in ("passkey", "security_key"))
    return round(100 * good / len(methods))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Synced or device bound", [('kind(0x1D)', 'synced'), ('kind(0x05)', 'device bound'), ('kind(0x08)', 'synced')]))
    results.append(check("Task 2: Share of phishing resistant sign ins", [('share(["passkey", "sms", "passkey", "totp"])', 50), ('share(["security_key", "passkey", "push"])', 67), ('share([])', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
