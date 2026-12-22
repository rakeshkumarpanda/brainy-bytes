# 1.3 Onsite, travel and ambiguity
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


# ================================================================== task 1: Chase the stale assumptions
# Write stale(log, today, days). Each item of log is (text, status, day_written), where day_written
# is a whole number day. Return the texts of items whose status is "open" and whose age, today -
# day_written, is more than days. Oldest first, and keep the log order when two have the same age.
# Why it works: A short list of the oldest open guesses is the best thing to bring to the Monday
# call.

def stale(log, today, days):
    rows = [(today - day, i, text) for i, (text, status, day) in enumerate(log) if status == "open" and today - day > days]
    rows.sort(key=lambda r: (-r[0], r[1]))
    return [text for _, _, text in rows]


# ================================================================== task 2: Plan a day by access level
# Write plan_day(items, access). Each item is (name, needs), where needs is "none", "read" or
# "full", in that order of power. access is one of the same three. Return a dict with two lists:
# "do", the names your access allows, and "blocked", the other names, each in the original order.
# Why it works: Knowing exactly what your access allows keeps every onsite day useful.

def plan_day(items, access):
    rank = {"none": 0, "read": 1, "full": 2}
    out = {"do": [], "blocked": []}
    for name, needs in items:
        out["do" if rank[needs] <= rank[access] else "blocked"].append(name)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Chase the stale assumptions", [('stale([("UTC dates", "open", 1), ("late means 11am", "open", 8)], 10, 5)', ['UTC dates']), ('stale([("a", "confirmed", 1), ("b", "open", 3), ("c", "open", 1)], 12, 5)', ['c', 'b']), ('stale([("a", "open", 10)], 12, 5)', []), ('stale([("a", "wrong", 1), ("b", "open", 2), ("c", "open", 2)], 20, 5)', ['b', 'c'])]))
    results.append(check("Task 2: Plan a day by access level", [('plan_day([("shadow users", "none"), ("query tables", "read")], "none")', {'do': ['shadow users'], 'blocked': ['query tables']}), ('plan_day([("shadow users", "none"), ("query tables", "read"), ("deploy", "full")], "read")', {'do': ['shadow users', 'query tables'], 'blocked': ['deploy']}), ('plan_day([("deploy", "full"), ("demo", "read")], "full")', {'do': ['deploy', 'demo'], 'blocked': []}), ('plan_day([], "none")', {'do': [], 'blocked': []})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
