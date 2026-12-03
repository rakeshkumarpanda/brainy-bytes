# 1.2 Extractors: catch values from responses
# Model solutions. Try practice.py first.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: A regex extractor
# Write extract(body, pattern, default). Use re.search, return group 1 of the first match, or the
# default when nothing matches.
# Why it works: Exactly what template $1$ with Match No. 1 does.

import re

def extract(body, pattern, default):
    m = re.search(pattern, body)
    return m.group(1) if m else default


# ================================================================== task 2: Match No. -1
# Write extract_all(name, values). values is the list of matches. Return a dictionary with name_1,
# name_2 and so on, plus name_matchNr as a string count. Values are kept as strings.
# Why it works: JMeter variables are always text.

def extract_all(name, values):
    out = {f"{name}_{i}": str(v) for i, v in enumerate(values, 1)}
    out[f"{name}_matchNr"] = str(len(values))
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A regex extractor", [('extract(\'<input name="csrf" value="ab12">\', r\'value="(\\w+)"\', "NOT_FOUND")', 'ab12'), ('extract("nothing", r"id=(\\d+)", "NOT_FOUND")', 'NOT_FOUND')]))
    results.append(check("Task 2: Match No. -1", [('extract_all("id", [1, 2])', {'id_1': '1', 'id_2': '2', 'id_matchNr': '2'}), ('extract_all("x", [])', {'x_matchNr': '0'})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
