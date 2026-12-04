# 1.2 HTTP requests and the managers that make JMeter act like a browser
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


# ================================================================== task 1: Fill from defaults
# Write fill(sampler, defaults). Both are dictionaries with the same keys. Return a new dictionary
# that uses the sampler value when it is not empty, else the default.
# Why it works: This is how HTTP Request Defaults work.

def fill(sampler, defaults):
    return {k: sampler.get(k) or defaults[k] for k in defaults}


# ================================================================== task 2: Merge header managers
# Write merge(outer, inner). Each is a list of (name, value) pairs. Return a dictionary with all
# headers. When both have the same name (ignore upper and lower case), the inner value wins. Keep
# the name as written in the list it comes from, lower case is fine to return.
# Why it works: Header names are not case sensitive in HTTP.

def merge(outer, inner):
    out = {}
    for name, value in outer + inner:
        out[name.lower()] = value
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fill from defaults", [('fill({"server": "", "port": ""}, {"server": "localhost", "port": "8080"})', {'server': 'localhost', 'port': '8080'}), ('fill({"server": "shop.test", "port": ""}, {"server": "localhost", "port": "8080"})', {'server': 'shop.test', 'port': '8080'})]))
    results.append(check("Task 2: Merge header managers", [('merge([("User-Agent", "A")], [("Content-Type", "json")])', {'user-agent': 'A', 'content-type': 'json'}), ('merge([("Accept", "x")], [("accept", "y")])', {'accept': 'y'}), ('merge([], [])', {})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
