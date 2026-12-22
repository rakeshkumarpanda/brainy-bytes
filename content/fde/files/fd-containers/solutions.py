# 5.1 Containers and Kubernetes for customer installs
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


# ================================================================== task 1: Which layers rebuild
# Write rebuilt(n, changed). A Dockerfile has n layers numbered from 1. changed is the number of the
# first layer whose input changed, or 0 when nothing changed. Return a list of n strings, "cached"
# for each layer before the change and "rebuilt" for the changed layer and every layer after it.
# Why it works: This one rule explains why the order of lines in a Dockerfile decides how fast every
# build is.

def rebuilt(n, changed):
    out = []
    for layer in range(1, n + 1):
        out.append("rebuilt" if changed and layer >= changed else "cached")
    return out


# ================================================================== task 2: Lint a customer’s values
# Write lint(values). values is a dict with image (a string), replicas (an int), resources (a dict)
# and env (a dict of strings). Return a list of problems, in this order, only for the rules that
# fail: "pin digest" when the image does not contain @sha256:, "one replica" when replicas is under
# 2, "no resources" when resources lacks either requests or limits, and "plain secret" once when any
# env key contains PASSWORD and has a non empty value.
# Why it works: A ten line linter run before every install catches the mistakes a customer’s
# reviewer would find, and finds them first.

def lint(values):
    problems = []
    if "@sha256:" not in values["image"]:
        problems.append("pin digest")
    if values["replicas"] < 2:
        problems.append("one replica")
    res = values["resources"]
    if "requests" not in res or "limits" not in res:
        problems.append("no resources")
    if any("PASSWORD" in k and v for k, v in values["env"].items()):
        problems.append("plain secret")
    return problems


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which layers rebuild", [('rebuilt(5, 3)', ['cached', 'cached', 'rebuilt', 'rebuilt', 'rebuilt']), ('rebuilt(3, 0)', ['cached', 'cached', 'cached']), ('rebuilt(2, 1)', ['rebuilt', 'rebuilt']), ('rebuilt(4, 4)', ['cached', 'cached', 'cached', 'rebuilt'])]))
    results.append(check("Task 2: Lint a customer’s values", [('lint({"image": "r/app@sha256:ab", "replicas": 3, "resources": {"requests": {}, "limits": {}}, "env": {}})', []), ('lint({"image": "r/app:1.0", "replicas": 1, "resources": {}, "env": {}})', ['pin digest', 'one replica', 'no resources']), ('lint({"image": "r/app@sha256:ab", "replicas": 2, "resources": {"requests": {}}, "env": {"DB_PASSWORD": "x", "API_PASSWORD": "y"}})', ['no resources', 'plain secret']), ('lint({"image": "r/app@sha256:ab", "replicas": 2, "resources": {"requests": {}, "limits": {}}, "env": {"DB_PASSWORD": ""}})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
