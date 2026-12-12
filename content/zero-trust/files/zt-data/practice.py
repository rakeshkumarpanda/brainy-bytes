# 2.2 Protecting data: discovery, labels, encryption keys and watching use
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


# ================================================================== task 1: Suggest a label
# Write label(text). Return "Highly confidential" if the text contains a 16 digit run (digits
# possibly separated by single spaces or dashes in groups of 4), "Confidential" if it contains an
# email address, else "Internal".
# Hint: Two regular expressions.

import re

def label(text):
    # your code here
    pass


# ================================================================== task 2: A DLP decision
# Write dlp(label, action, managed). Return "block" for "Highly confidential" with action
# "external_share" or "download" on an unmanaged device. Return "warn" for "Confidential" with
# "external_share". Otherwise "allow".
# Hint: Most sensitive first.

def dlp(label, action, managed):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Suggest a label", [('label("card 4111 1111 1111 1111")', 'Highly confidential'), ('label("write to ana@school.example")', 'Confidential'), ('label("lunch at noon")', 'Internal')]))
    results.append(check("Task 2: A DLP decision", [('dlp("Highly confidential", "external_share", True)', 'block'), ('dlp("Highly confidential", "download", False)', 'block'), ('dlp("Highly confidential", "download", True)', 'allow'), ('dlp("Confidential", "external_share", True)', 'warn'), ('dlp("Internal", "external_share", False)', 'allow')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
