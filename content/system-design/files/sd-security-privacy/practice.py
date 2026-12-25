# 7.8 Security and privacy architecture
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


# ================================================================== task 1: What can a stolen part reach
# Write reach(rights, start). rights is a dictionary. For each part of a system it holds a list of
# the parts it may use. If a part is taken over, the attacker can use everything that this part may
# use, and go on from there. Return a sorted list of all parts that he can reach from start, without
# start itself. The rights may form circles.
# Hint: Remember what you have already seen, or a circle never ends.

def reach(rights, start):
    # your code here
    return []


# ================================================================== task 2: Plan the deletion of one person
# Write plan(places, key_backup_days). places is a list of triples: name, whether it can be changed,
# and whether the data in it is encrypted with a key for each person. Places that can be changed get
# the action "delete". Places that cannot be changed but are encrypted get "shred". The others get
# "wait". Return a pair: a list of (name, action) in the given order, and the number of days until
# nobody can read the shredded data. This is key_backup_days if at least one place is shredded,
# otherwise 0.
# Hint: Real deletion comes first, also for places that are encrypted.

def plan(places, key_backup_days):
    # your code here
    return ([], 0)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: What can a stolen part reach", [('reach({"web": ["orders"], "orders": ["db", "queue"], "queue": [], "db": [], "salaries": ["db"]}, "web")', ['db', 'orders', 'queue']), ('reach({"web": [], "orders": ["db"], "db": []}, "web")', []), ('reach({"a": ["b"], "b": ["c"], "c": ["a"]}, "a")', ['b', 'c']), ('reach({"build": ["registry", "secrets"], "secrets": ["db", "payments"]}, "build")', ['db', 'payments', 'registry', 'secrets'])]))
    results.append(check("Task 2: Plan the deletion of one person", [('plan([("database", True, True), ("event log", False, True), ("search", True, False), ("old archive", False, False)], 7)', ([('database', 'delete'), ('event log', 'shred'), ('search', 'delete'), ('old archive', 'wait')], 7)), ('plan([("database", True, False)], 7)', ([('database', 'delete')], 0)), ('plan([], 7)', ([], 0)), ('plan([("backup", False, True)], 0)', ([('backup', 'shred')], 0))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
