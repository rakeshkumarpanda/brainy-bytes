# 1.2 Network detection with Suricata and Zeek: alerts, logs and hunting patterns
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


# ================================================================== task 1: Beacon detector
# Write is_beacon(times, max_cv=0.25, min_gaps=8). times is a sorted list of connection times in
# seconds. Work out the gaps. Return True only if there are at least min_gaps gaps and the
# population standard deviation divided by the mean gap is below max_cv.
# Why it works: Real hunts add destination rarity and data sizes to cut false positives.

from statistics import mean, pstdev

def is_beacon(times, max_cv=0.25, min_gaps=8):
    gaps = [b - a for a, b in zip(times, times[1:])]
    if len(gaps) < min_gaps:
        return False
    return pstdev(gaps) / mean(gaps) < max_cv


# ================================================================== task 2: DNS label checker
# Write odd_queries(queries, min_len=25, min_entropy=3.5). For each query, take the first label
# (text before the first dot). Return the list of queries, in order, whose first label is longer
# than min_len and has Shannon entropy above min_entropy bits per character.
# Why it works: The second test shows why length alone is not enough.

import math
from collections import Counter

def odd_queries(queries, min_len=25, min_entropy=3.5):
    out = []
    for q in queries:
        label = q.split(".")[0]
        if len(label) <= min_len:
            continue
        counts = Counter(label)
        e = -sum(n / len(label) * math.log2(n / len(label)) for n in counts.values())
        if e > min_entropy:
            out.append(q)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Beacon detector", [('is_beacon([0, 60, 120, 180, 240, 300, 360, 420, 480])', True), ('is_beacon([0, 5, 200, 210, 600, 601, 900, 1000, 1300])', False), ('is_beacon([0, 60, 120])', False)]))
    results.append(check("Task 2: DNS label checker", [('odd_queries(["www.example.com", "a9f3k2l0qz8x7v6b5n4m1p0o9i8u7.d.example"])', ['a9f3k2l0qz8x7v6b5n4m1p0o9i8u7.d.example']), ('odd_queries(["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.example"])', []), ('odd_queries([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
