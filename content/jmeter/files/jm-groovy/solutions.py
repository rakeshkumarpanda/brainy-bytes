# 2.1 Groovy scripting with JSR223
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


# ================================================================== task 1: Pick the cheapest
# Write cheapest(json_text). The text is a JSON list of products with id, name and price. Return a
# dictionary with cheapId (id as text) and cheapName. For an empty list return {"cheapId": "1",
# "cheapName": "none"}, like the PostProcessor.
# Why it works: JMeter variables are text, so the id becomes a string.

import json

def cheapest(json_text):
    items = json.loads(json_text)
    if not items:
        return {"cheapId": "1", "cheapName": "none"}
    c = min(items, key=lambda p: p["price"])
    return {"cheapId": str(c["id"]), "cheapName": c["name"]}


# ================================================================== task 2: vars or props
# Write counts(threads, loops). Return a pair: the list of each thread vars.count at the end, and
# the final props.count.
# Why it works: The same numbers the real run logged.

def counts(threads, loops):
    return [loops] * threads, threads * loops


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick the cheapest", [('cheapest(\'[{"id": 3, "name": "Bag", "price": 899}, {"id": 1, "name": "Pen", "price": 20}]\')', {'cheapId': '1', 'cheapName': 'Pen'}), ('cheapest("[]")', {'cheapId': '1', 'cheapName': 'none'})]))
    results.append(check("Task 2: vars or props", [('counts(3, 2)', ([2, 2, 2], 6)), ('counts(1, 4)', ([4], 4))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
