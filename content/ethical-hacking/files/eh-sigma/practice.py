# 1.2 Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: A Sigma style block matcher
# Write matches(event, block). block maps keys like "Image|endswith" or "User" (no modifier means
# equals) to a list of values. Every key must match (AND), and for each key any value may match
# (OR). Compare in lower case. Support the modifiers endswith, startswith and contains. A missing
# field never matches.
# Hint: Split each key on the vertical bar, then test each value with the right string method.

def matches(event, block):
    # your code here
    pass


# ================================================================== task 2: A rule test runner
# Write run_tests(rule, must, must_not). rule is a function that takes an event and returns True or
# False. Return a dict {"passed": p, "failed": f} where a must event passes if rule returns True and
# a must_not event passes if rule returns False.
# Hint: Count passes for both lists, then failed is the rest.

def run_tests(rule, must, must_not):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A Sigma style block matcher", [('matches({"Image": "C:/x/powershell.exe"}, {"Image|endswith": ["powershell.exe", "cmd.exe"]})', True), ('matches({"Image": "C:/x/notepad.exe"}, {"Image|endswith": ["powershell.exe"]})', False), ('matches({"Image": "C:/x/cmd.exe", "User": "ASHA"}, {"Image|endswith": ["cmd.exe"], "User": ["asha"]})', True), ('matches({"User": "asha"}, {"Image|contains": ["cmd"]})', False)]))
    results.append(check("Task 2: A rule test runner", [('run_tests(lambda e: e > 5, [6, 7], [1, 2])', {'passed': 4, 'failed': 0}), ('run_tests(lambda e: e > 5, [3], [9])', {'passed': 0, 'failed': 2}), ('run_tests(lambda e: True, [], [1])', {'passed': 0, 'failed': 1})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
