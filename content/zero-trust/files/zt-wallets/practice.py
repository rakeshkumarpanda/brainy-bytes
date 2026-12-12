# 2.1 Digital identity wallets: verifiable credentials, SD-JWT and the EU wallet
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


# ================================================================== task 1: Only what is needed
# Write share(card, need). card is a dict and need a list of keys. Return a dict with only those
# keys that exist in card.
# Hint: A dict comprehension.

def share(card, need):
    # your code here
    pass


# ================================================================== task 2: An SD-JWT digest
# Write digest(salt, name, value). Build the JSON array [salt, name, value] with no spaces,
# base64url encode it without padding to get the disclosure, then return the base64url (no padding)
# SHA-256 of the disclosure text.
# Hint: Two base64url steps and one hash.

import base64, hashlib, json

def digest(salt, name, value):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Only what is needed", [('share({"a": 1, "b": 2, "c": 3}, ["b"])', {'b': 2}), ('share({"a": 1}, ["a", "z"])', {'a': 1}), ('share({}, ["a"])', {})]))
    results.append(check("Task 2: An SD-JWT digest", [('len(digest("s", "age_over_18", True))', 43), ('digest("a", "b", 1) == digest("a", "b", 1)', True), ('digest("a", "b", 1) == digest("x", "b", 1)', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
