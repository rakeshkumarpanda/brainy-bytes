# 2.1 Deepfakes, watermarks and content provenance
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


# ================================================================== task 1: Check a content record
# Write record_status(file_hash, record). record is a dict with keys "hash" and "signed" (True or
# False), or None. Return "missing" if record is None, "unsigned" if not signed, "changed" if the
# hash differs, otherwise "valid".
# Why it works: “Missing” is not proof of a fake. It means unverified.

def record_status(file_hash, record):
    if record is None:
        return "missing"
    if not record["signed"]:
        return "unsigned"
    if record["hash"] != file_hash:
        return "changed"
    return "valid"


# ================================================================== task 2: When does a payment need a callback?
# Write needs_callback(amount, new_payee, channel). Return True if the amount is above 50000, or the
# payee is new, or the channel is "video" or "voice". Otherwise False.
# Why it works: Process stops the fraud even when the fake is perfect.

def needs_callback(amount, new_payee, channel):
    return amount > 50000 or new_payee or channel in ("video", "voice")


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a content record", [('record_status("ab", None)', 'missing'), ('record_status("ab", {"hash": "ab", "signed": False})', 'unsigned'), ('record_status("ab", {"hash": "cd", "signed": True})', 'changed'), ('record_status("ab", {"hash": "ab", "signed": True})', 'valid')]))
    results.append(check("Task 2: When does a payment need a callback?", [('needs_callback(1000, False, "email")', False), ('needs_callback(1000, False, "video")', True), ('needs_callback(60000, False, "email")', True), ('needs_callback(10, True, "portal")', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
