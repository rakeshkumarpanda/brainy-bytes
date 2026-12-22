# 5.3 On-prem, private cloud and air-gapped deployments
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Check a bundle against its checksums
# Write bad_files(manifest, actual). Both are dicts from file name to a checksum string. manifest is
# what was built, actual is what arrived. Return a sorted list of file names from manifest that are
# missing from actual or whose checksum differs. Ignore extra files in actual.
# Why it works: The site runs exactly this check, with sha256sum -c, before any file from the bundle
# is loaded.

def bad_files(manifest, actual):
    return sorted(name for name, digest in manifest.items() if actual.get(name) != digest)


# ================================================================== task 2: Offline licence state
# Write licence_state(today, expires, warn_days, grace_days). All are whole day numbers. Let left =
# expires - today. Return "ok" when left is more than warn_days, "warn" when left is from 1 to
# warn_days, "grace" when left is from 0 down to more than minus grace_days, and "read only"
# otherwise.
# Why it works: The boundaries are where real outages happen, so the tests check the first and last
# day of each band.

def licence_state(today, expires, warn_days, grace_days):
    left = expires - today
    if left > warn_days:
        return "ok"
    if left > 0:
        return "warn"
    if left > -grace_days:
        return "grace"
    return "read only"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a bundle against its checksums", [('bad_files({"a": "1", "b": "2"}, {"a": "1", "b": "2"})', []), ('bad_files({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "9"})', ['b', 'c']), ('bad_files({}, {"x": "1"})', []), ('bad_files({"z": "1", "m": "2"}, {})', ['m', 'z'])]))
    results.append(check("Task 2: Offline licence state", [('licence_state(300, 400, 30, 30)', 'ok'), ('licence_state(370, 400, 30, 30)', 'warn'), ('licence_state(371, 400, 30, 30)', 'warn'), ('licence_state(400, 400, 30, 30)', 'grace'), ('licence_state(429, 400, 30, 30)', 'grace'), ('licence_state(430, 400, 30, 30)', 'read only')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
