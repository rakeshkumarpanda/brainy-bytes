# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Model solutions. Try practice.py first.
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
# Why it works: Going level by level finds the shortest chain first, and the set of visited names
# keeps groups that contain each other from sending you in circles. In the fifth test the
# alphabetical way over b and c is longer, so z wins. A real system walks from the document back to
# the person, because there are usually fewer facts on that side, and it stops at a maximum depth.

def may(facts, person, thing):
    chains, seen = [[person]], {person}
    while chains:
        longer = []
        for chain in sorted(chains):
            for who, what in sorted(facts):
                if who == chain[-1] and what not in seen:
                    if what == thing:
                        return chain + [what]
                    seen.add(what)
                    longer.append(chain + [what])
        chains = longer
    return None


# ================================================================== task 2: How long does the right survive?
# Write windows(services, revoked_at). services maps a name to a dictionary. Each has "exp", the
# second at which the token ends. It can also have "push", the second at which the message about the
# revocation arrives, and "cache", a pair (asked_at, seconds), which means that the service asked
# the login server at asked_at, remembers the answer for seconds and then asks again. A service
# closes the door at the earliest of these moments, but never before revoked_at. An answer that was
# fetched at revoked_at or later is already a no. Return the list of pairs (seconds after the
# revocation, name), the longest window first, and names in alphabetical order for equal windows.
# Why it works: The fourth test has an answer that was remembered until second 50, long before the
# revocation. The next request asks again and gets a no, so the window is 0. When you do this
# exercise with a real system, the longest line at the top is nearly always a surprise: an export
# job, a signed link or a token for a script without an end.

def windows(services, revoked_at):
    out = []
    for name, s in services.items():
        ends = [s["exp"]]
        if "push" in s:
            ends.append(s["push"])
        if "cache" in s:
            asked, seconds = s["cache"]
            ends.append(revoked_at if asked >= revoked_at else asked + seconds)
        out.append((max(0, min(ends) - revoked_at), name))
    return sorted(out, key=lambda x: (-x[0], x[1]))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Is there a path?", [('may([("carl", "leads"), ("leads", "team"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', ['carl', 'leads', 'team', 'tea', 'plan']), ('may([("carl", "leads"), ("team", "tea"), ("tea", "plan")], "carl", "plan")', None), ('may([("a", "g"), ("g", "h"), ("h", "g"), ("h", "d")], "a", "d")', ['a', 'g', 'h', 'd']), ('may([("a", "z"), ("a", "b"), ("z", "d"), ("b", "d")], "a", "d")', ['a', 'b', 'd']), ('may([("a", "b"), ("b", "c"), ("c", "d"), ("a", "z"), ("z", "d")], "a", "d")', ['a', 'z', 'd']), ('may([("g", "h"), ("h", "g")], "a", "g")', None)]))
    results.append(check("Task 2: How long does the right survive?", [('windows({"orders": {"exp": 600}, "mail": {"exp": 600, "push": 102}}, 100)', [(500, 'orders'), (2, 'mail')]), ('windows({"a": {"exp": 600, "cache": (90, 30)}, "b": {"exp": 110, "cache": (90, 30)}}, 100)', [(20, 'a'), (10, 'b')]), ('windows({"a": {"exp": 600, "cache": (100, 30)}, "b": {"exp": 50}}, 100)', [(0, 'a'), (0, 'b')]), ('windows({"a": {"exp": 600, "cache": (20, 30)}}, 100)', [(0, 'a')]), ('windows({}, 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
