# 2.2 Careers in identity and zero trust: roles, certificates and proof
# Model solutions. Try practice.py first.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: A study plan
# Write plan(topics, hours_per_week). topics is a list of (name, weeks). Return the total hours.
# Why it works: Steady weekly hours beat cramming.

def plan(topics, hours_per_week):
    return sum(weeks for _, weeks in topics) * hours_per_week


# ================================================================== task 2: A skills gap
# Write gap(need, have). need is a list, have a list. Return a tuple (percent ready rounded to a
# whole number, list of missing skills in need order).
# Why it works: Extra skills you have do not count towards this role.

def gap(need, have):
    missing = [s for s in need if s not in have]
    return round(100 * (len(need) - len(missing)) / len(need)), missing


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A study plan", [('plan([("a", 2), ("b", 3)], 6)', 30), ('plan([], 6)', 0), ('plan([("x", 1)], 10)', 10)]))
    results.append(check("Task 2: A skills gap", [('gap(["a", "b", "c", "d"], ["a"])', (25, ['b', 'c', 'd'])), ('gap(["a"], ["a", "z"])', (100, [])), ('gap(["a", "b", "c"], [])', (0, ['a', 'b', 'c']))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
