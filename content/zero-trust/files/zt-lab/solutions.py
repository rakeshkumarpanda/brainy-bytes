# 3.1 Your identity lab: Docker, Keycloak and developer tools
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


# ================================================================== task 1: Read a discovery document
# Write endpoints(doc). doc is a dict. Return a list of the keys that end with "_endpoint", sorted.
# Why it works: Apps read the discovery document instead of hard coding addresses.

def endpoints(doc):
    return sorted(k for k in doc if k.endswith("_endpoint"))


# ================================================================== task 2: Exact redirect URI matching
# Write allowed(registered, asked). registered is a list of exact URIs. Return True only if asked is
# exactly equal to one of them. No prefix or wildcard matching.
# Why it works: OAuth 2.1 and RFC 9700 require exact matching, because loose matching has let codes
# leak to attackers.

def allowed(registered, asked):
    return asked in registered


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read a discovery document", [('endpoints({"issuer": "x", "token_endpoint": "t", "authorization_endpoint": "a"})', ['authorization_endpoint', 'token_endpoint']), ('endpoints({})', [])]))
    results.append(check("Task 2: Exact redirect URI matching", [('allowed(["https://app.example/cb"], "https://app.example/cb")', True), ('allowed(["https://app.example/cb"], "https://app.example/cb/../evil")', False), ('allowed(["https://app.example/cb"], "https://app.example.evil.test/cb")', False), ('allowed([], "x")', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
