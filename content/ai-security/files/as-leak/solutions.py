# 1.3 Data leakage and system prompts: keeping secrets secret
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


# ================================================================== task 1: Mask PAN numbers
# Write mask_pan(text) that replaces every Indian PAN number (five capital letters, four digits, one
# capital letter, as a whole word) with [PAN]. Pattern: [A-Z]{5}[0-9]{4}[A-Z] with word boundaries.
# Why it works: Local ID formats need their own rules.

import re

def mask_pan(text):
    return re.sub(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", "[PAN]", text)


# ================================================================== task 2: Find answers that leak the canary
# Write leaky(answers, canary). Return the indexes of answers that contain the canary, ignoring
# upper or lower case.
# Why it works: Scan every output in production the same way.

def leaky(answers, canary):
    c = canary.lower()
    return [i for i, a in enumerate(answers) if c in a.lower()]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mask PAN numbers", [('mask_pan("PAN ABCDE1234F on file")', 'PAN [PAN] on file'), ('mask_pan("none here")', 'none here'), ('mask_pan("XYZAB9999Z,ABCDE1234F")', '[PAN],[PAN]')]))
    results.append(check("Task 2: Find answers that leak the canary", [('leaky(["ok", "x CNRY-1 y", "fine"], "cnry-1")', [1]), ('leaky([], "c")', []), ('leaky(["c", "C"], "c")', [0, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
