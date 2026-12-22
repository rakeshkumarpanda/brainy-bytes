# 2.4 Problem decomposition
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


# ================================================================== task 1: Find leaves in two branches
# Write overlap(branches). branches is a dictionary from a branch name to a list of leaf names.
# Return a sorted list of the leaf names, in lower case, that appear in more than one branch.
# Compare leaves in lower case.
# Why it works: A leaf in two branches means two people may build the same thing.

def overlap(branches):
    where = {}
    for name, leaves in branches.items():
        for leaf in leaves:
            where.setdefault(leaf.lower(), set()).add(name)
    return sorted(k for k, v in where.items() if len(v) > 1)


# ================================================================== task 2: Build order from dependencies
# Write build_order(parts). parts is a dictionary from a part name to the list of parts it needs.
# Repeat: take every part not yet placed whose needs are all placed, sort them alphabetically and
# add them to the order. Return the order as a list. If at some point nothing can be placed but
# parts remain, return "loop".
# Why it works: The same order tells the team what can start today and what must wait.

def build_order(parts):
    order = []
    while len(order) < len(parts):
        ready = sorted(p for p, needs in parts.items() if p not in order and all(n in order for n in needs))
        if not ready:
            return "loop"
        order.extend(ready)
    return order


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find leaves in two branches", [('overlap({"Intake": ["Scanned forms", "Inbox"], "Forms": ["scanned forms"]})', ['scanned forms']), ('overlap({"A": ["x"], "B": ["y"]})', []), ('overlap({"A": ["b", "a"], "B": ["a", "b"], "C": ["c"]})', ['a', 'b'])]))
    results.append(check("Task 2: Build order from dependencies", [('build_order({"a": [], "b": ["a"], "c": ["b"]})', ['a', 'b', 'c']), ('build_order({"ui": ["api", "db"], "api": ["db"], "db": []})', ['db', 'api', 'ui']), ('build_order({"x": ["y"], "y": ["x"]})', 'loop'), ('build_order({"b": [], "a": [], "c": ["a", "b"]})', ['a', 'b', 'c'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
