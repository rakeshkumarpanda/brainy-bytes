# 1.3 Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A regularity scorer
# Write cv(times). times is a sorted list of connection times in seconds with at least 3 entries.
# Compute the gaps between neighbours and return their population standard deviation divided by
# their mean, rounded to 3 decimals.
# Why it works: Low values mean very regular timing, a classic hunting lead.

import statistics

def cv(times):
    gaps = [b - a for a, b in zip(times, times[1:])]
    return round(statistics.pstdev(gaps) / statistics.mean(gaps), 3)


# ================================================================== task 2: A first seen finder
# Write first_seen(history, today). history is a set of domains. today is a list of (host, domain).
# Return a dict mapping each domain not in history to a sorted list of the distinct hosts that
# contacted it.
# Why it works: First seen domains are one of the most productive daily hunts.

def first_seen(history, today):
    out = {}
    for host, dom in today:
        if dom not in history:
            out.setdefault(dom, set()).add(host)
    return {d: sorted(h) for d, h in out.items()}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A regularity scorer", [('cv([0, 300, 600, 900])', 0.0), ('cv([0, 100, 300])', 0.333), ('cv([0, 10, 20, 40])', 0.354)]))
    results.append(check("Task 2: A first seen finder", [('first_seen({"a.example"}, [("h1", "a.example"), ("h2", "b.example"), ("h1", "b.example")])', {'b.example': ['h1', 'h2']}), ('first_seen({"a.example"}, [("h1", "a.example")])', {}), ('first_seen(set(), [("h2", "x.example"), ("h2", "x.example")])', {'x.example': ['h2']})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
