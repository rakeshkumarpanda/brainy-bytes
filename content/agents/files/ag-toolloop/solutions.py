# 1.2 The tool loop in depth: parallel calls, retries and side effects
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Should we retry?
# Write should_retry(status, attempt, max_tries). Return False if attempt + 1 >= max_tries.
# Otherwise return True for 408, 429, 500, 502, 503 and 504, and False for any other status.
# Why it works: Getting this wrong either wastes money or hides real bugs.

def should_retry(status, attempt, max_tries):
    if attempt + 1 >= max_tries:
        return False
    return status in {408, 429, 500, 502, 503, 504}


# ================================================================== task 2: An idempotent booking tool
# Write a class Booker with a method book(train, key). The first call with a new key adds train to
# self.made (a list) and returns "PNR-" followed by the number of bookings so far. A call with a key
# seen before returns the same string as the first time and books nothing. Test call:
# run_bookings(calls) is given, it returns the list of results plus the number of bookings.
# Why it works: Every tool with side effects in a real agent should work this way.

class Booker:
    def __init__(self):
        self.made = []
        self.seen = {}

    def book(self, train, key):
        if key in self.seen:
            return self.seen[key]
        self.made.append(train)
        self.seen[key] = "PNR-" + str(len(self.made))
        return self.seen[key]

def run_bookings(calls):
    b = Booker()
    out = [b.book(t, k) for t, k in calls]
    return out + [len(b.made)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Should we retry?", [('should_retry(503, 0, 4)', True), ('should_retry(429, 2, 4)', True), ('should_retry(503, 3, 4)', False), ('should_retry(400, 0, 4)', False), ('should_retry(200, 0, 4)', False)]))
    results.append(check("Task 2: An idempotent booking tool", [('run_bookings([["A", "k1"], ["A", "k1"], ["B", "k2"]])', ['PNR-1', 'PNR-1', 'PNR-2', 2]), ('run_bookings([])', [0]), ('run_bookings([["A", "x"], ["A", "y"]])', ['PNR-1', 'PNR-2', 2])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
