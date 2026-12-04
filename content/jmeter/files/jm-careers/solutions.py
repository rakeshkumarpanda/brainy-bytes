# 5.1 Tools, projects and careers in performance testing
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


# ================================================================== task 1: Lint a plan
# Write lint(xml_text). Return a list of the testname of every enabled element whose guiclass is
# ViewResultsFullVisualizer or whose tag starts with BeanShell, in document order. An element is
# enabled unless it has enabled="false".
# Why it works: Run it in your pipeline before every load test.

import xml.etree.ElementTree as ET

def lint(xml_text):
    out = []
    for el in ET.fromstring(xml_text).iter():
        if el.get("enabled") == "false":
            continue
        if el.get("guiclass") == "ViewResultsFullVisualizer" or el.tag.startswith("BeanShell"):
            out.append(el.get("testname"))
    return out


# ================================================================== task 2: Plan the project days
# Write split_days(weeks, weights). There are weeks × 5 working days. Return a list with each
# phase’s days, rounded to whole days and at least 1.
# Why it works: A simple version of the rule in the project animation, which also hands out the days
# lost to rounding.

def split_days(weeks, weights):
    days = weeks * 5
    total = sum(weights)
    return [max(1, round(w / total * days)) for w in weights]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Lint a plan", [('lint(\'<a><ResultCollector guiclass="ViewResultsFullVisualizer" testname="Tree" enabled="true"/><BeanShellSampler testname="BS"/></a>\')', ['Tree', 'BS']), ('lint(\'<a><ResultCollector guiclass="ViewResultsFullVisualizer" testname="Tree" enabled="false"/></a>\')', []), ('lint(\'<a><HTTPSamplerProxy testname="Home"/></a>\')', [])]))
    results.append(check("Task 2: Plan the project days", [('split_days(6, [1, 1, 3, 2, 1, 3, 2, 1])', [2, 2, 6, 4, 2, 6, 4, 2]), ('split_days(1, [1, 1])', [2, 2]), ('split_days(2, [1, 9])', [1, 9])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
