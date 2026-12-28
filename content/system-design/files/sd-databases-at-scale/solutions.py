# 3.7 Databases at scale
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


# ================================================================== task 1: Which tables are in danger
# Write in_danger(tables, oldest_tx_minutes). Each table is a dictionary with name, rows, dead, age
# and optionally scale (default 0.2). Return a list of texts in the order of the tables. For each
# table, in this order: if dead is greater than 50 + scale × rows, add "NAME: vacuum due". If dead
# is greater than rows, add "NAME: bloated". If age is greater than 500,000,000, add "NAME: freeze
# now". At the end, if any table is due or bloated and the oldest transaction has been open for more
# than 30 minutes, add "close the old transaction first".
# Why it works: The numbers for a real check come from pg_stat_user_tables, pg_class and
# pg_stat_activity. The last message is the most useful one, because without it people start VACUUM
# by hand again and again and wonder why nothing changes.

def in_danger(tables, oldest_tx_minutes):
    out, dirty = [], False
    for t in tables:
        due = t["dead"] > 50 + t.get("scale", 0.2) * t["rows"]
        bloated = t["dead"] > t["rows"]
        dirty = dirty or due or bloated
        if due:
            out.append(f"{t['name']}: vacuum due")
        if bloated:
            out.append(f"{t['name']}: bloated")
        if t["age"] > 500_000_000:
            out.append(f"{t['name']}: freeze now")
    if dirty and oldest_tx_minutes > 30:
        out.append("close the old transaction first")
    return out


# ================================================================== task 2: A table that charges for reading
# Write a class Table with put(pk, sk, size), which stores or replaces an item, and query(pk,
# prefix="", newest=False, limit=None, strong=False, where=None). The query takes the items of this
# partition whose sort key begins with the prefix, sorted by sort key, in reverse if newest is true,
# and only the first limit of them. These are the items that are read. If where is a function, only
# those items whose sort key passes it are returned, but all items read are charged. Return the pair
# (list of sort keys, units). Units: the total size of the read items divided by 4,096 and rounded
# up, at least 1, and half of that if strong is false.
# Why it works: The fourth test is the heart of it. The filter returns one order and pays for nine.
# Since the limit also works before the filter, a query with a limit of 10 and a filter can return
# nothing at all, although there are matches further on. This surprises many people in real
# projects.

import math


class Table:
    def __init__(self):
        self.parts = {}

    def put(self, pk, sk, size):
        self.parts.setdefault(pk, {})[sk] = size

    def query(self, pk, prefix="", newest=False, limit=None, strong=False, where=None):
        part = self.parts.get(pk, {})
        read = sorted((k for k in part if k.startswith(prefix)), reverse=newest)[:limit]
        units = max(1, math.ceil(sum(part[k] for k in read) / 4096))
        found = [k for k in read if where is None or where(k)]
        return found, units if strong else units / 2


def demo():
    t = Table()
    for n in range(1, 10):
        t.put("c1", f"ORDER#{n}", 1000)
    t.put("c1", "PROFILE", 200)
    t.put("c2", "ORDER#1", 9000)
    return t


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which tables are in danger", [('in_danger([{"name": "a", "rows": 1000, "dead": 250, "age": 5}], 0)', []), ('in_danger([{"name": "a", "rows": 1000, "dead": 251, "age": 5}], 0)', ['a: vacuum due']), ('in_danger([{"name": "a", "rows": 10, "dead": 40, "age": 5}], 90)', ['a: bloated', 'close the old transaction first']), ('in_danger([{"name": "big", "rows": 1000000, "dead": 20000, "age": 600000000, "scale": 0.01}], 5)', ['big: vacuum due', 'big: freeze now']), ('in_danger([{"name": "x", "rows": 100, "dead": 0, "age": 500000001}], 90)', ['x: freeze now'])]))
    results.append(check("Task 2: A table that charges for reading", [('demo().query("c1", "PROFILE", strong=True)', (['PROFILE'], 1)), ('demo().query("c1", "ORDER#", newest=True, limit=3)', (['ORDER#9', 'ORDER#8', 'ORDER#7'], 0.5)), ('demo().query("c1", "ORDER#", strong=True)[1]', 3), ('demo().query("c1", "ORDER#", strong=True, where=lambda k: k.endswith("4"))', (['ORDER#4'], 3)), ('demo().query("c2", strong=False)', (['ORDER#1'], 1.5)), ('demo().query("nobody", strong=True)', ([], 1))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
