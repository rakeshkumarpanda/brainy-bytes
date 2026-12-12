# 1.2 AWS IAM: principals, policies, evaluation logic and guard rails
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


# ================================================================== task 1: Match an action
# Write matches(pattern, action) where pattern may use * as a wildcard, like "s3:Get*". Use
# fnmatch.fnmatchcase.
# Hint: fnmatchcase keeps case.

import fnmatch

def matches(pattern, action):
    # your code here
    pass


# ================================================================== task 2: Evaluate the layers
# Write evaluate(deny, scp, identity, boundary) with booleans (boundary may be None for no
# boundary). Return "deny" if deny is True, or scp is False, or identity is False, or boundary is
# False. Otherwise "allow".
# Hint: None is not False.

def evaluate(deny, scp, identity, boundary):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Match an action", [('matches("s3:Get*", "s3:GetObject")', True), ('matches("s3:Get*", "s3:PutObject")', False), ('matches("*", "ec2:RunInstances")', True), ('matches("s3:getobject", "s3:GetObject")', False)]))
    results.append(check("Task 2: Evaluate the layers", [('evaluate(False, True, True, None)', 'allow'), ('evaluate(True, True, True, None)', 'deny'), ('evaluate(False, False, True, None)', 'deny'), ('evaluate(False, True, True, False)', 'deny'), ('evaluate(False, True, False, True)', 'deny')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
