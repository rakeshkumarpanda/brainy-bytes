# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: Count the queries of a loop
# Write count_queries(rows, levels, mode). A loop goes over rows objects and follows a chain of
# levels foreign keys for each one, for example book, author, city is 2 levels. mode is "one",
# "peers" or "join" (select_related for the whole chain). Return the number of queries, including
# the first one. With 0 rows only the first query is sent.
# Why it works: The first three numbers are those of the program in the second lesson. The empty
# list is easy to forget: without an object nobody touches a relation.

def count_queries(rows, levels, mode):
    if mode == "join" or rows == 0:
        return 1
    if mode == "peers":
        return 1 + levels
    return 1 + rows * levels


# ================================================================== task 2: A cache with a fresh and an old age
# Write the class TwoAges(fresh, keep) with get(key, now, build). If a value is younger than fresh
# seconds, return it. If it is younger than keep, return it as well, and note that the key should be
# renewed in self.renew, a set. If there is none or it is too old, call build(), store the result
# with the time now, remove the key from renew and return it. The function play with the tests is
# given.
# Why it works: Exactly at the limit a value counts as too old, so the comparison is "smaller than".
# In a real site a job looks into renew and builds the new values, and no visitor ever waits.

class TwoAges:
    def __init__(self, fresh, keep):
        self.fresh, self.keep = fresh, keep
        self.data, self.renew = {}, set()

    def get(self, key, now, build):
        if key in self.data:
            value, made = self.data[key]
            if now - made < self.fresh:
                return value
            if now - made < self.keep:
                self.renew.add(key)
                return value
        value = build()
        self.data[key] = (value, now)
        self.renew.discard(key)
        return value


def play(times, fresh=10, keep=60):
    cache, built = TwoAges(fresh, keep), []

    def build():
        built.append(1)
        return len(built)
    return [(cache.get("k", t, build), sorted(cache.renew)) for t in times]


# ================================================================== task 3: Size the pools of a deployment
# Write pool_plan(limit, reserved, services). PostgreSQL allows limit connections, and reserved of
# them stay free. services is a dict from a name to (containers, extra, workers), where extra is the
# number of additional containers during a deploy. All pools have the same size. Return the largest
# size that fits when all services deploy at the same moment, or 0 if not even 1 fits.
# Why it works: The first plan has 10 processes for 90 connections. The third has 160 processes and
# no size that fits. There you need PgBouncer or fewer workers.

def pool_plan(limit, reserved, services):
    processes = sum((containers + extra) * workers for containers, extra, workers in services.values())
    return max(0, (limit - reserved) // processes)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count the queries of a loop", [('count_queries(50, 1, "one")', 51), ('count_queries(50, 2, "one")', 101), ('count_queries(50, 2, "peers")', 3), ('count_queries(50, 2, "join")', 1), ('count_queries(0, 2, "peers")', 1), ('count_queries(0, 3, "one")', 1)]))
    results.append(check("Task 2: A cache with a fresh and an old age", [('play([0, 5])', [[1, []], [1, []]]), ('play([0, 10])', [[1, []], [1, ['k']]]), ('play([0, 59, 60])', [[1, []], [1, ['k']], [2, []]]), ('play([0, 100, 105])', [[1, []], [2, []], [2, []]])]))
    results.append(check("Task 3: Size the pools of a deployment", [('pool_plan(100, 10, {"web": (4, 1, 2)})', 9), ('pool_plan(100, 10, {"web": (4, 1, 2), "jobs": (2, 1, 1)})', 6), ('pool_plan(100, 10, {"web": (30, 10, 4)})', 0), ('pool_plan(20, 0, {"web": (1, 1, 2)})', 5)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
