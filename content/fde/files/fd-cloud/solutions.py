# 5.2 AWS, Azure and GCP for FDEs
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


# ================================================================== task 1: Find untagged resources
# Write missing_tags(resources, required). resources is a list of dicts with name (a string) and
# tags (a dict). required is a list of tag keys. Return the names of the resources that lack at
# least one required key or have an empty value for it, in the order given.
# Why it works: Untagged resources are the ones nobody can explain on the bill, so this check
# belongs in every install pipeline.

def missing_tags(resources, required):
    out = []
    for r in resources:
        if any(not r["tags"].get(key) for key in required):
            out.append(r["name"])
    return out


# ================================================================== task 2: Decide an IAM request
# Write decide(statements, action, resource). statements is a list of dicts with effect ("Allow" or
# "Deny"), action and resource, each a pattern where * matches any text. Return "explicit deny" if
# any Deny matches both, else "allow" if any Allow matches both, else "implicit deny". Use
# fnmatch.fnmatchcase for the patterns.
# Why it works: The order of statements never matters in AWS evaluation, which is why the third test
# puts the Deny first and the result is the same.

from fnmatch import fnmatchcase

def decide(statements, action, resource):
    allowed = False
    for st in statements:
        if fnmatchcase(action, st["action"]) and fnmatchcase(resource, st["resource"]):
            if st["effect"] == "Deny":
                return "explicit deny"
            allowed = True
    return "allow" if allowed else "implicit deny"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find untagged resources", [('missing_tags([{"name": "db", "tags": {"project": "fde", "owner": "it"}}, {"name": "gpu", "tags": {"project": "fde"}}], ["project", "owner"])', ['gpu']), ('missing_tags([], ["project"])', []), ('missing_tags([{"name": "a", "tags": {"project": ""}}, {"name": "b", "tags": {"project": "x"}}], ["project"])', ['a']), ('missing_tags([{"name": "a", "tags": {}}, {"name": "b", "tags": {}}], [])', [])]))
    results.append(check("Task 2: Decide an IAM request", [('decide([{"effect": "Allow", "action": "s3:Get*", "resource": "bkt/*"}], "s3:GetObject", "bkt/a.csv")', 'allow'), ('decide([{"effect": "Allow", "action": "s3:*", "resource": "bkt/*"}, {"effect": "Deny", "action": "s3:*", "resource": "bkt/hr/*"}], "s3:GetObject", "bkt/hr/pay.csv")', 'explicit deny'), ('decide([{"effect": "Deny", "action": "s3:*", "resource": "bkt/hr/*"}, {"effect": "Allow", "action": "s3:*", "resource": "bkt/*"}], "s3:GetObject", "bkt/hr/pay.csv")', 'explicit deny'), ('decide([{"effect": "Allow", "action": "s3:GetObject", "resource": "bkt/*"}], "s3:DeleteObject", "bkt/a.csv")', 'implicit deny'), ('decide([], "s3:GetObject", "bkt/a.csv")', 'implicit deny')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
