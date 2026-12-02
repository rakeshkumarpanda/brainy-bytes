# 2.1 Defence frameworks: MITRE ATT&CK, D3FEND, the Kill Chain, the Pyramid of Pain and NIST CSF 2.0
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


# ================================================================== task 1: Tactic coverage
# Write coverage(scores). scores maps tactic names to 0 (blind), 1 (logged only) or 2 (detect or
# block). Return the percent of the 15 Enterprise tactics that score 2, rounded to 1 decimal.
# Tactics missing from the dict count as 0.
# Why it works: Coverage maps are the simplest way to show managers where the blind spots are.

def coverage(scores):
    good = sum(1 for v in scores.values() if v == 2)
    return round(good / 15 * 100, 1)


# ================================================================== task 2: Pyramid of Pain levels
# Write pain(ind) that returns 1 for a hex hash of length 32, 40 or 64, 2 for an IPv4 address (four
# numbers 0 to 255 joined by dots), 3 for a domain (letters, digits and hyphens with at least one
# dot, ending in letters), and 6 for anything else.
# Why it works: Tools that sort indicators this way help analysts see quickly when they are only
# blocking the bottom of the pyramid.

import re

def pain(ind):
    if re.fullmatch(r"[0-9a-fA-F]+", ind) and len(ind) in (32, 40, 64):
        return 1
    parts = ind.split(".")
    if len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return 2
    if re.fullmatch(r"([A-Za-z0-9-]+\.)+[A-Za-z]{2,}", ind):
        return 3
    return 6


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Tactic coverage", [('coverage({"Initial Access": 2, "Impact": 2, "Discovery": 1})', 13.3), ('coverage({})', 0.0), ('coverage({t: 2 for t in "abcdefghijklmno"})', 100.0)]))
    results.append(check("Task 2: Pyramid of Pain levels", [('pain("44d88612fea8a8f36de82e1278abb02f")', 1), ('pain("203.0.113.50")', 2), ('pain("login-update.example")', 3), ('pain("sign in then forward mail")', 6), ('pain("300.1.1.1")', 6)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
