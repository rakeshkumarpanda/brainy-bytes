# 2.2 AI laws around the world: US, India, China, UK, Korea and more
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Missing local duties
# Write missing_duties(rules, built). rules maps a market to a list of duties, built is a set.
# Return a dict of market to the list of duties not in built, keeping only markets with something
# missing.
# Why it works: Use it as a launch gate.

def missing_duties(rules, built):
    out = {}
    for market, needs in rules.items():
        miss = [n for n in needs if n not in built]
        if miss:
            out[market] = miss
    return out


# ================================================================== task 2: Next deadlines
# Write upcoming(deadlines, today, n). deadlines maps names to ISO date strings like "2027-12-02",
# today is an ISO string. Return the names of the next n deadlines on or after today, earliest
# first.
# Why it works: Plan work backwards from each date.

def upcoming(deadlines, today, n):
    future = sorted((d, name) for name, d in deadlines.items() if d >= today)
    return [name for d, name in future[:n]]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Missing local duties", [('missing_duties({"EU": ["a", "b"], "IN": ["a"]}, {"a"})', {'EU': ['b']}), ('missing_duties({}, set())', {}), ('missing_duties({"CN": ["x"]}, set())', {'CN': ['x']})]))
    results.append(check("Task 2: Next deadlines", [('upcoming({"a": "2027-01-01", "b": "2026-01-01", "c": "2028-08-02"}, "2026-12-03", 1)', ['a']), ('upcoming({"a": "2027-01-01", "c": "2028-08-02"}, "2026-12-03", 5)', ['a', 'c']), ('upcoming({}, "2026-12-03", 2)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
