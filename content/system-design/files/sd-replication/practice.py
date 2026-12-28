# 3.5 Replication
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


# ================================================================== task 1: A reader that never goes back
# Copies are given as a list of dictionaries with name, lsn (how far this copy has come) and lag_ms
# (how long it takes to answer). The primary has the same form. Write choose(marker, copies,
# primary), which returns the name of the quickest copy whose lsn is at least marker, or the name of
# the primary if there is none. If two are equally quick, take the first. Then write session(events,
# copies, primary). An event is ("write", lsn) or ("read",). A write sets the marker to its lsn if
# this is larger. A read chooses a server, moves the marker to the lsn of the chosen server if that
# is larger, and adds the name to the result. Return the list of names.
# Hint: min returns the first of several equal ones, which is what the task asks for.

def choose(marker, copies, primary):
    # your code here
    return primary["name"]


def session(events, copies, primary):
    # your code here
    return []


# ================================================================== task 2: A counter that can be merged
# A state is a pair of dictionaries, (plus, minus), each from the name of a device to a number.
# Write change(state, me, n), which returns a new state in which device me has counted n. A negative
# n goes into minus as a positive number. Do not change the old state. Write merge(a, b) and
# value(state).
# Hint: Copy the dictionaries first, then change your own place only.

def change(state, me, n):
    # your code here
    return state


def merge(a, b):
    # your code here
    return a


def value(state):
    # your code here
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A reader that never goes back", [('choose(100, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'b'), ('choose(125, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'p'), ('choose(0, [{"name": "a", "lsn": 90, "lag_ms": 5}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'a'), ('session([("read",), ("write", 110), ("read",), ("write", 130), ("read",)], [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['a', 'b', 'p']), ('session([("write", 100), ("read",), ("read",)], [{"name": "a", "lsn": 99, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 9}, {"name": "c", "lsn": 100, "lag_ms": 9}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['b', 'b'])]))
    results.append(check("Task 2: A counter that can be merged", [('value(change(({}, {}), "a", 5))', 5), ('value(change(change(({}, {}), "a", 5), "a", -7))', -2), ('merge(({"a": 5}, {}), ({"a": 3, "b": 2}, {"a": 1}))', ({'a': 5, 'b': 2}, {'a': 1})), ('value(merge(merge(({"a": 5}, {}), ({"b": 2}, {"b": 1})), ({"b": 2}, {"b": 1})))', 6), ('(lambda s: (change(s, "a", 1), s)[1])(({"a": 1}, {}))', ({'a': 1}, {}))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
