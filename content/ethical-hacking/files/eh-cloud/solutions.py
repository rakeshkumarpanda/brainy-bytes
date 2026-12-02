# 1.1 Cloud defence: shared responsibility, IAM, storage, logging and posture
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


# ================================================================== task 1: A wildcard permission finder
# Write risky(statements). Each statement is (action, resource). Return the list of actions where
# the action is "*", ends with ":*", or the resource is "*", in the same order, without repeats.
# Why it works: Wildcards are the first thing every cloud review looks for.

def risky(statements):
    out = []
    for action, resource in statements:
        if (action == "*" or action.endswith(":*") or resource == "*") and action not in out:
            out.append(action)
    return out


# ================================================================== task 2: An access key reviewer
# Write review(age, unused) for one key, both in days. Return "disable" if unused for more than 45
# days, else "rotate" if older than 90 days, else "ok".
# Why it works: Unused keys are pure risk with no benefit.

def review(age, unused):
    if unused > 45:
        return "disable"
    if age > 90:
        return "rotate"
    return "ok"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A wildcard permission finder", [('risky([("s3:GetObject", "arn:x"), ("*", "*")])', ['*']), ('risky([("iam:*", "arn:y"), ("s3:GetObject", "*")])', ['iam:*', 's3:GetObject']), ('risky([])', [])]))
    results.append(check("Task 2: An access key reviewer", [('review(400, 1)', 'rotate'), ('review(210, 160)', 'disable'), ('review(35, 2)', 'ok'), ('review(90, 45)', 'ok')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
