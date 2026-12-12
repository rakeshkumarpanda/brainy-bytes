# 3.1 Workload identity: federation, SPIFFE and life without stored secrets
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Exact subject match
# Write ok_sub(sub, allowed) where allowed is a list of exact subject strings. Return True only for
# an exact match.
# Why it works: Exact matches are the safest trust condition.

def ok_sub(sub, allowed):
    return sub in allowed


# ================================================================== task 2: Validate a SPIFFE ID
# Write parse(spiffe_id, domain). If it does not start with "spiffe://" return None. Split the rest
# at the first "/" into trust domain and path. If the trust domain is not domain, return None.
# Otherwise return the path starting with "/".
# Why it works: Real SPIFFE libraries also check allowed characters.

def parse(spiffe_id, domain):
    if not spiffe_id.startswith("spiffe://"):
        return None
    rest = spiffe_id[len("spiffe://"):]
    td, _, path = rest.partition("/")
    if td != domain:
        return None
    return "/" + path


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Exact subject match", [('ok_sub("repo:a/b:ref:refs/heads/main", ["repo:a/b:ref:refs/heads/main"])', True), ('ok_sub("repo:a/b:ref:refs/heads/dev", ["repo:a/b:ref:refs/heads/main"])', False), ('ok_sub("repo:a/bc:ref:refs/heads/main", ["repo:a/b:ref:refs/heads/main"])', False)]))
    results.append(check("Task 2: Validate a SPIFFE ID", [('parse("spiffe://a.example/ns/p/sa/x", "a.example")', '/ns/p/sa/x'), ('parse("https://a.example/x", "a.example")', None), ('parse("spiffe://b.example/x", "a.example")', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
