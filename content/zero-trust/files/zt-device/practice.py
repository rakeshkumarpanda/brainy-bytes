# 1.1 Device trust: posture signals, compliance, personal devices and admin workstations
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


# ================================================================== task 1: Posture score
# Write score(d). d is a dict of booleans for "os_patched", "disk_encrypted", "edr_running",
# "screen_lock". Return how many are True.
# Hint: Count Trues.

def score(d):
    # your code here
    pass


# ================================================================== task 2: Access tier
# Write tier(managed, score). Unmanaged devices get "browser". Managed with score 4 get "full".
# Managed with score 3 get "limited". Otherwise "blocked".
# Hint: Managed first.

def tier(managed, score):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Posture score", [('score({"os_patched": True, "disk_encrypted": True, "edr_running": True, "screen_lock": True})', 4), ('score({"os_patched": False, "disk_encrypted": True, "edr_running": False, "screen_lock": True})', 2)]))
    results.append(check("Task 2: Access tier", [('tier(False, 4)', 'browser'), ('tier(True, 4)', 'full'), ('tier(True, 3)', 'limited'), ('tier(True, 1)', 'blocked')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
