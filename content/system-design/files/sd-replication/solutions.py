# 3.5 Replication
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


# ================================================================== task 1: A reader that never goes back
# Copies are given as a list of dictionaries with name, lsn (how far this copy has come) and lag_ms
# (how long it takes to answer). The primary has the same form. Write choose(marker, copies,
# primary), which returns the name of the quickest copy whose lsn is at least marker, or the name of
# the primary if there is none. If two are equally quick, take the first. Then write session(events,
# copies, primary). An event is ("write", lsn) or ("read",). A write sets the marker to its lsn if
# this is larger. A read chooses a server, moves the marker to the lsn of the chosen server if that
# is larger, and adds the name to the result. Return the list of names.
# Why it works: The marker does two jobs. After a write it makes sure that the reader finds his own
# change. After a read it makes sure that the page does not go back, because the next copy must know
# at least as much as the last one. Forgetting the second job is the usual mistake, and then only
# half of the complaints disappear.

def choose(marker, copies, primary):
    ready = [c for c in copies if c["lsn"] >= marker]
    if not ready:
        return primary["name"]
    return min(ready, key=lambda c: c["lag_ms"])["name"]


def session(events, copies, primary):
    position = {s["name"]: s["lsn"] for s in [*copies, primary]}
    marker, answers = 0, []
    for event in events:
        if event[0] == "write":
            marker = max(marker, event[1])
        else:
            name = choose(marker, copies, primary)
            marker = max(marker, position[name])
            answers.append(name)
    return answers


# ================================================================== task 2: A counter that can be merged
# A state is a pair of dictionaries, (plus, minus), each from the name of a device to a number.
# Write change(state, me, n), which returns a new state in which device me has counted n. A negative
# n goes into minus as a positive number. Do not change the old state. Write merge(a, b) and
# value(state).
# Why it works: The fourth test merges the same state twice, and the result must not change. If you
# had added in place of taking the larger number, it would give 7. The last test finds the mistake
# of changing the old state. A state that was already sent to somebody must stay as it was.

def change(state, me, n):
    plus, minus = dict(state[0]), dict(state[1])
    side = plus if n >= 0 else minus
    if n:
        side[me] = side.get(me, 0) + abs(n)
    return plus, minus


def merge(a, b):
    def larger(x, y):
        return {k: max(x.get(k, 0), y.get(k, 0)) for k in sorted(x.keys() | y.keys())}
    return larger(a[0], b[0]), larger(a[1], b[1])


def value(state):
    return sum(state[0].values()) - sum(state[1].values())


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A reader that never goes back", [('choose(100, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'b'), ('choose(125, [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'p'), ('choose(0, [{"name": "a", "lsn": 90, "lag_ms": 5}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', 'a'), ('session([("read",), ("write", 110), ("read",), ("write", 130), ("read",)], [{"name": "a", "lsn": 90, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 5}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['a', 'b', 'p']), ('session([("write", 100), ("read",), ("read",)], [{"name": "a", "lsn": 99, "lag_ms": 1}, {"name": "b", "lsn": 120, "lag_ms": 9}, {"name": "c", "lsn": 100, "lag_ms": 9}], {"name": "p", "lsn": 130, "lag_ms": 2})', ['b', 'b'])]))
    results.append(check("Task 2: A counter that can be merged", [('value(change(({}, {}), "a", 5))', 5), ('value(change(change(({}, {}), "a", 5), "a", -7))', -2), ('merge(({"a": 5}, {}), ({"a": 3, "b": 2}, {"a": 1}))', ({'a': 5, 'b': 2}, {'a': 1})), ('value(merge(merge(({"a": 5}, {}), ({"b": 2}, {"b": 1})), ({"b": 2}, {"b": 1})))', 6), ('(lambda s: (change(s, "a", 1), s)[1])(({"a": 1}, {}))', ({'a': 1}, {}))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
