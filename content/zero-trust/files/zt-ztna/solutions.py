# 1.2 Zero trust network access: from VPNs to per app access, SASE and microsegmentation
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


# ================================================================== task 1: Reach with a stolen password
# Write reach(mode, all_apps, allowed). If mode is "vpn" return sorted(all_apps). If "ztna" return
# sorted(allowed).
# Why it works: The difference is the blast radius of one stolen password.

def reach(mode, all_apps, allowed):
    return sorted(all_apps) if mode == "vpn" else sorted(allowed)


# ================================================================== task 2: A segment rule
# Write blocked_flows(flows, allow). flows and allow are lists of (src, dst, port). Return the flows
# not in allow, in the same order.
# Why it works: These are the flows a microsegmentation tool would drop and alert on.

def blocked_flows(flows, allow):
    ok = set(allow)
    return [f for f in flows if f not in ok]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Reach with a stolen password", [('reach("vpn", ["b", "a", "c"], ["a"])', ['a', 'b', 'c']), ('reach("ztna", ["b", "a", "c"], ["c", "a"])', ['a', 'c'])]))
    results.append(check("Task 2: A segment rule", [('blocked_flows([("web", "api", 443), ("web", "db", 5432)], [("web", "api", 443)])', [('web', 'db', 5432)]), ('blocked_flows([], [])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
