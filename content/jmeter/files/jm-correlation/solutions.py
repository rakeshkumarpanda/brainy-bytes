# 1.3 Correlation: carry fresh values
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


# ================================================================== task 1: Find the dynamic values
# Write dynamic(first, second). Both are dictionaries of request values from two recordings. Return
# a sorted list of the names whose values differ.
# Why it works: Every name in this list needs an extractor.

def dynamic(first, second):
    return sorted(k for k in first if first[k] != second.get(k))


# ================================================================== task 2: Build the next request
# Write order_request(login_json, cart_json). Both are JSON strings. Read token from the login
# answer and cartId from the cart answer. Return a dictionary with keys header set to "Bearer " +
# token and body set to a dictionary with the cartId.
# Why it works: The same work two JSON Extractors and a Header Manager do.

import json

def order_request(login_json, cart_json):
    token = json.loads(login_json)["token"]
    cart = json.loads(cart_json)["cartId"]
    return {"header": "Bearer " + token, "body": {"cartId": cart}}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the dynamic values", [('dynamic({"csrf": "a1", "user": "asha"}, {"csrf": "b2", "user": "asha"})', ['csrf']), ('dynamic({"x": 1}, {"x": 1})', [])]))
    results.append(check("Task 2: Build the next request", [('order_request(\'{"token": "t1"}\', \'{"cartId": "C9"}\')', {'header': 'Bearer t1', 'body': {'cartId': 'C9'}})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
