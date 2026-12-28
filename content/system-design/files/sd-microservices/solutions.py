# 6.8 Monolith to microservices and back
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


# ================================================================== task 1: Find the circle between modules
# Write circle(uses). uses is a dict from the name of a module to the list of modules it uses.
# Return the sorted list of all modules that are part of a circle, that means that they can reach
# themselves by following the uses. A module that merely leads into a circle does not belong to it.
# A name without an entry uses nothing.
# Why it works: Modules in a circle can only be understood, tested and taken out together, so in
# truth they are one module. A guard in the build should run this check on the list of what has been
# agreed.

def circle(uses):
    def reach(start):
        seen, todo = set(), list(uses.get(start, []))
        while todo:
            m = todo.pop()
            if m not in seen:
                seen.add(m)
                todo.extend(uses.get(m, []))
        return seen
    return sorted(m for m in uses if m in reach(m))


# ================================================================== task 2: Which program does the customer meet
# Write route(path, user, plan). plan is a dict from the beginning of a path to the percentage of
# customers who get the new program, for example {"/price": 10}. The longest beginning that fits
# decides. A customer gets "new" if user % 100 is smaller than the percentage, and otherwise "old".
# A path that is not in the plan goes to "old".
# Why it works: The unknown path goes to the old program, since that one knows everything. The
# longest beginning lets you keep a difficult corner back while the rest has already moved. And
# because the number of the customer decides, he meets the same program every time.

def route(path, user, plan):
    fitting = [p for p in plan if path.startswith(p)]
    if not fitting:
        return "old"
    return "new" if user % 100 < plan[max(fitting, key=len)] else "old"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the circle between modules", [('circle({"orders": ["catalogue"], "payment": ["orders"], "catalogue": []})', []), ('circle({"orders": ["payment"], "payment": ["orders"], "reports": ["orders"]})', ['orders', 'payment']), ('circle({"a": ["b"], "b": ["c"], "c": ["a"], "d": ["d"]})', ['a', 'b', 'c', 'd']), ('circle({"a": ["x"]})', [])]))
    results.append(check("Task 2: Which program does the customer meet", [('route("/price/7", 105, {"/price": 10})', 'new'), ('route("/price/7", 110, {"/price": 10})', 'old'), ('route("/price/students", 5, {"/price": 100, "/price/students": 0})', 'old'), ('route("/basket", 5, {"/price": 100})', 'old'), ('route("/basket", 99, {"/": 100})', 'new')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
