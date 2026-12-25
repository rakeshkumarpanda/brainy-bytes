# 8.15 Staff level design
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


# ================================================================== task 1: The longest chain
# Write programme(work). The dictionary work maps the name of a piece to a pair: its weeks and the
# list of pieces that must be finished before. The pieces can stand in any order. Return a pair: the
# week in which the programme ends, and a sorted list of all pieces that may not be late by a single
# week without moving the end. If pieces wait for each other in a circle, return (None, []).
# Why it works: The forward way gives the earliest end of each piece. The backward way asks when
# each piece must be finished at the latest. Where both are equal, there is no spare time. In the
# second test two pieces are equally long, so both are critical. A single path from the end would
# have shown only one of them, and the other would have surprised you.

def programme(work):
    end, open_ = {}, dict(work)
    while open_:
        ready = [n for n, (w, needs) in open_.items() if all(x in end for x in needs)]
        if not ready:
            return None, []
        for n in ready:
            weeks, needs = open_.pop(n)
            end[n] = max((end[x] for x in needs), default=0) + weeks
    last = max(end.values(), default=0)
    latest = {n: last for n in work}
    for n in sorted(work, key=lambda n: -end[n]):
        for x in work[n][1]:
            latest[x] = min(latest[x], latest[n] - work[n][0])
    return last, sorted(n for n in work if latest[n] == end[n])


# ================================================================== task 2: From which month on is building cheaper
# Write wins(build, care, fee, growth, months). Building costs build at the start and care in each
# month. Renting costs fee a month in the first year. After each 12 months the fee is multiplied by
# 1 + growth / 100. Return the first month, from 1 to months, in which the sum for building is
# smaller than the sum for renting, or 0 if that does not happen. The sums are compared at the end
# of the month.
# Why it works: Month 12 still belongs to the first year, so the exponent is (month − 1) // 12. In
# the first test the sums are equal after 24 months, and building is smaller only from month 25.
# Such an off by one decides nothing in real life, but a test that catches it shows that you have
# thought about the border.

def wins(build, care, fee, growth, months):
    built, rented = build, 0
    for month in range(1, months + 1):
        built += care
        rented += fee * (1 + growth / 100) ** ((month - 1) // 12)
        if built < rented:
            return month
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The longest chain", [('programme({"a": (4, []), "b": (6, ["a"]), "c": (9, ["a"]), "d": (5, ["b"]), "e": (3, ["c", "d"])})', [18, ['a', 'b', 'd', 'e']]), ('programme({"end": (1, ["x", "y"]), "x": (2, []), "y": (2, [])})', [3, ['end', 'x', 'y']]), ('programme({"a": (1, ["b"]), "b": (1, ["a"])})', [None, []]), ('programme({})', [0, []])]))
    results.append(check("Task 2: From which month on is building cheaper", [('wins(120000, 2000, 7000, 0, 60)', 25), ('wins(162000, 4500, 4000, 50, 60)', 47), ('wins(162000, 4500, 4000, 0, 60)', 0), ('wins(1000, 0, 2000, 10, 12)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
