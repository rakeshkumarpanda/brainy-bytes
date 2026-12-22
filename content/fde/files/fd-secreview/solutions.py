# 4.3 Passing the customer’s security review
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Which flows cross a boundary
# Write crossings(nodes, flows). nodes is a dictionary from node name to zone. flows is a list of
# (source, destination) pairs. Return the list of flows, in the given order, whose two nodes are in
# different zones.
# Why it works: This is the first filter of every threat model: look hardest where control changes
# hands.

def crossings(nodes, flows):
    return [(a, b) for a, b in flows if nodes[a] != nodes[b]]


# ================================================================== task 2: Build a remediation plan
# Write plan(findings, start_day). findings is a list of (id, severity) pairs, severity one of
# "critical", "high", "medium", "low" with targets of 7, 30, 90 and 180 days. Return a list of (id,
# due_day) pairs where due_day = start_day + target, sorted by due_day and then by id.
# Why it works: A plan sorted by due date is what the security reviewer wants to see on the weekly
# call.

def plan(findings, start_day):
    target = {"critical": 7, "high": 30, "medium": 90, "low": 180}
    rows = [(fid, start_day + target[sev]) for fid, sev in findings]
    return sorted(rows, key=lambda r: (r[1], r[0]))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which flows cross a boundary", [('crossings({"A": "internet", "B": "customer", "C": "customer"}, [("A", "B"), ("B", "C")])', [('A', 'B')]), ('crossings({"A": "customer", "B": "customer"}, [("A", "B")])', []), ('crossings({"App": "customer", "Model": "vendor", "Log": "vendor"}, [("App", "Model"), ("Model", "Log"), ("Model", "App")])', [('App', 'Model'), ('Model', 'App')])]))
    results.append(check("Task 2: Build a remediation plan", [('plan([("F-2", "low"), ("F-1", "critical")], 0)', [('F-1', 7), ('F-2', 180)]), ('plan([("F-9", "high"), ("F-3", "high"), ("F-4", "medium")], 10)', [('F-3', 40), ('F-9', 40), ('F-4', 100)]), ('plan([], 5)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
