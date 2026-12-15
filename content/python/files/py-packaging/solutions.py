# 3.5 Packaging: virtual environments, pyproject.toml, uv and PyPI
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


# ================================================================== task 1: Sort version numbers correctly
# Write newest_first(versions) that returns the versions sorted from newest to oldest. Every version
# has the form "major.minor.patch" with whole numbers. Sorting the strings as text is wrong:
# "1.10.0" must come before "1.9.0".
# Why it works: Real tools use packaging.version.Version, which also understands pre releases like
# 2.0.0rc1 and post releases.

def newest_first(versions):
    return sorted(versions, key=lambda v: tuple(int(x) for x in v.split(".")), reverse=True)


# ================================================================== task 2: Check a version against a rule
# Write fits(version, spec). spec is rules joined by commas, each one of >=, <=, >, <, ==, !=
# followed by a version, such as ">=13,<15". Versions have one to three whole number parts. Missing
# parts count as 0, so "13" equals "13.0.0". Return True when every rule holds.
# Why it works: The real rules (PEP 440) add ~=, wildcards like ==1.4.*, and pre releases. pip and
# uv use the packaging library to read them.

import operator

OPS = [(">=", operator.ge), ("<=", operator.le), ("==", operator.eq), ("!=", operator.ne), (">", operator.gt), ("<", operator.lt)]


def norm(v):
    parts = [int(x) for x in v.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def fits(version, spec):
    for rule in spec.split(","):
        rule = rule.strip()
        for sign, op in OPS:
            if rule.startswith(sign):
                if not op(norm(version), norm(rule[len(sign):])):
                    return False
                break
    return True


# ================================================================== task 3: An install order for a dependency map
# Write install_order(needs). needs maps each package to a list of packages it needs. Return a list
# where every package appears after everything it needs. When several packages are ready at the same
# time, take them in alphabetical order. If there is a cycle, return ["cycle"]. Packages that only
# appear as needs must be installed too.
# Why it works: graphlib.TopologicalSorter in the standard library does the same, and installers run
# this idea on every install. The alphabetical tie break makes the result the same on every machine,
# which matters for reproducible builds.

import heapq


def install_order(needs):
    graph = {p: set(d) for p, d in needs.items()}
    for deps in needs.values():
        for d in deps:
            graph.setdefault(d, set())
    waiting = {p: len(d) for p, d in graph.items()}
    users = {p: [] for p in graph}
    for p, deps in graph.items():
        for d in deps:
            users[d].append(p)
    ready = [p for p, n in waiting.items() if n == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        p = heapq.heappop(ready)
        order.append(p)
        for u in users[p]:
            waiting[u] -= 1
            if waiting[u] == 0:
                heapq.heappush(ready, u)
    return order if len(order) == len(graph) else ["cycle"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sort version numbers correctly", [('newest_first(["1.9.0", "1.10.0", "1.2.11"])', ['1.10.0', '1.9.0', '1.2.11']), ('newest_first(["0.1.0"])', ['0.1.0']), ('newest_first(["2.0.0", "10.0.0", "9.9.9"])', ['10.0.0', '9.9.9', '2.0.0'])]))
    results.append(check("Task 2: Check a version against a rule", [('fits("13.9.4", ">=13,<15")', True), ('fits("15.0.0", ">=13,<15")', False), ('fits("14.1", "!=14.1.0")', False), ('fits("9.0.0", ">8.10")', True), ('fits("2.0", "==2,<=2.0.0")', True)]))
    results.append(check("Task 3: An install order for a dependency map", [('install_order({"app": ["rich", "click"], "rich": ["pygments"], "click": [], "pygments": []})', ['click', 'pygments', 'rich', 'app']), ('install_order({"a": ["b"], "b": ["a"]})', ['cycle']), ('install_order({"web": ["db"]})', ['db', 'web'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
