# 2.1 Load balancers, proxies and gateways
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Two choices that also see errors
# Write pick(a, b, open_now, errors, penalty). a and b are the numbers of two servers that chance
# has chosen. open_now[s] is the number of open requests on server s, and errors[s] is the number of
# its recent errors. The score of a server is open_now + errors × penalty. Return the server with
# the lower score. If the scores are equal, return a.
# Hint: Calculate the two scores first, then compare once.

def pick(a, b, open_now, errors, penalty):
    # your code here
    return b


# ================================================================== task 2: Find the server on the ring
# Write owner(ring, position). ring is a list of pairs (point, server) in any order, with different
# points. Return the server of the first point that is equal to or larger than position. If there is
# none, walk over the top of the ring and return the server of the smallest point. An empty ring
# returns None.
# Hint: Sort the ring, search for the position, and use the remainder to jump back to the start.

def owner(ring, position):
    # your code here
    return "?"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Two choices that also see errors", [('pick(0, 1, [3, 5], [0, 0], 10)', 0), ('pick(0, 1, [0, 5], [2, 0], 10)', 1), ('pick(1, 0, [4, 4], [0, 0], 10)', 1), ('pick(2, 0, [1, 9, 0], [0, 0, 1], 0)', 2)]))
    results.append(check("Task 2: Find the server on the ring", [('owner([(50, "A"), (150, "B"), (300, "C")], 60)', 'B'), ('owner([(300, "C"), (50, "A"), (150, "B")], 150)', 'B'), ('owner([(50, "A"), (150, "B"), (300, "C")], 310)', 'A'), ('owner([], 5)', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
