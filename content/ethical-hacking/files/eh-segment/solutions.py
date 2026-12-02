# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A first match firewall
# Write decide(rules, src_zone, dst_zone, port). rules is a list of (src, dst, port, action) where
# any field may be "any". Return the action of the first matching rule, or "deny" if none match.
# Why it works: The second test shows why rule order matters.

def decide(rules, src_zone, dst_zone, port):
    for s, d, p, act in rules:
        if s in ("any", src_zone) and d in ("any", dst_zone) and p in ("any", port):
            return act
    return "deny"


# ================================================================== task 2: New connection detector
# Write new_pairs(baseline, today). Both are lists of (src, dst, port). Return a sorted list of
# distinct flows in today that are not in baseline.
# Why it works: Flow baselining is one of the most useful network detections.

def new_pairs(baseline, today):
    seen = set(baseline)
    return sorted({f for f in today if f not in seen})


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A first match firewall", [('decide([("web", "app", 8080, "allow")], "web", "app", 8080)', 'allow'), ('decide([("any", "db", "any", "deny"), ("app", "db", 5432, "allow")], "app", "db", 5432)', 'deny'), ('decide([], "x", "y", 1)', 'deny')]))
    results.append(check("Task 2: New connection detector", [('new_pairs([("a", "b", 1)], [("a", "b", 1), ("c", "d", 2), ("c", "d", 2)])', [('c', 'd', 2)]), ('new_pairs([], [])', []), ('new_pairs([("a", "b", 1)], [("a", "b", 2)])', [('a', 'b', 2)])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
