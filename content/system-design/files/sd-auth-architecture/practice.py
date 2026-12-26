# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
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


# ================================================================== task 1: Is there a path?
# Write may(facts, person, thing). facts is a list of pairs (who, what), which mean that who is in,
# or has access to, what. A person may be in groups, groups in groups, groups may have access to
# folders, and folders contain documents, written as the pair (folder, document). Return the
# shortest chain from the person to the thing as a list of names, both ends included, or None if
# there is none. If several chains are equally short, take the one that comes first in alphabetical
# order, compared name by name. Groups may contain each other.
# Hint: Go through the graph level by level, and remember where you have been.

def may(facts, person, thing):
    # your code here
    return None


# ================================================================== task 2: How long does the right survive?
# Write windows(services, revoked_at). services maps a name to a dictionary. Each has "exp", the
# second at which the token ends. It can also have "push", the second at which the message about the
# revocation arrives, and "cache", a pair (asked_at, seconds), which means that the service asked
# the login server at asked_at, remembers the answer for seconds and then asks again. A service
# closes the door at the earliest of these moments, but never before revoked_at. An answer that was
# fetched at revoked_at or later is already a no. Return the list of pairs (seconds after the
# revocation, name), the longest window first, and names in alphabetical order for equal windows.
# Hint: Collect all moments at which this door closes and take the earliest.

def windows(services, revoked_at):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Is there a path?", [('may([("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', ['carl', 'leads', 'team', 'tea', 'plan']), ('may([("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', None), ('may([("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")', ['a', 'g', 'h', 'd']), ('may([("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")', ['a', 'b', 'd']), ('may([("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")', ['a', 'z', 'd']), ('may([("g", "h"), ("h", "g")], "a", "g")', None)]))
    results.append(check("Task 2: How long does the right survive?", [('windows({"orders": {"exp": 600}, "mail": {"exp": 600, "push": 102}}, 100)', [(500, 'orders'), (2, 'mail')]), ('windows({"a": {"exp": 600, "cache": (90, 30)}, "b": {"exp": 110, "cache": (90, 30)}}, 100)', [(20, 'a'), (10, 'b')]), ('windows({"a": {"exp": 600, "cache": (100, 30)}, "b": {"exp": 50}}, 100)', [(0, 'a'), (0, 'b')]), ('windows({"a": {"exp": 600, "cache": (20, 30)}}, 100)', [(0, 'a')]), ('windows({}, 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
