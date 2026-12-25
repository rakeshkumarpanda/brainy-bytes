# 3.8 Sketches: Bloom, count-min and HyperLogLog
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


# ================================================================== task 1: Size a Bloom filter
# Write plan(keys, error). It returns the pair (m, k): the number of bits −keys × ln(error) ÷
# ln(2)², rounded up, and the number of hash functions m ÷ keys × ln(2), rounded to a whole number
# and at least 1. Then write alarms(m, k, keys), which returns the expected share of false alarms (1
# − e−k × keys ÷ m)k, rounded to 4 digits. At last write too_full(m, k, keys, limit), which returns
# the smallest number of keys that is a multiple of keys and has more alarms than limit.
# Why it works: The last two tests are the ones to remember. Twice the planned number of keys turns
# one percent into about sixteen, and four times makes more than half of all strangers pass. A
# filter should therefore always be planned for the largest day and watched.

import math


def plan(keys, error):
    m = math.ceil(-keys * math.log(error) / math.log(2) ** 2)
    return m, max(1, round(m / keys * math.log(2)))


def alarms(m, k, keys):
    return round((1 - math.exp(-k * keys / m)) ** k, 4)


def too_full(m, k, keys, limit):
    n = keys
    while alarms(m, k, n) <= limit:
        n += keys
    return n


# ================================================================== task 2: Count with registers
# The hash values are given as texts of bits, so that everything can be checked by hand. Write
# add(regs, bits, b). The first b bits choose the register, the rest are read up to the first 1, and
# its place, beginning with 1, is the rank. If there is no 1 in the rest, the rank is its length
# plus 1. Return a new list in which this register holds the larger of old value and rank. Write
# merge(x, y), which returns the registers for both together. Write estimate(regs, alpha): E = alpha
# × m² ÷ sum of 2 to the power of −M. If E is at most 2.5 × m and at least one register is 0, return
# m × ln(m ÷ number of zeros) instead. Round to one digit.
# Why it works: The last test uses the registers of the animation, and the answer is the same 113.
# With merge and add you have a complete HyperLogLog. A real one only takes more registers and a
# proper 64 bit hash.

import math


def add(regs, bits, b):
    i, rest = int(bits[:b], 2), bits[b:]
    rank = rest.find("1") + 1 or len(rest) + 1
    out = list(regs)
    out[i] = max(out[i], rank)
    return out


def merge(x, y):
    return [max(a, b) for a, b in zip(x, y)]


def estimate(regs, alpha):
    m, empty = len(regs), regs.count(0)
    e = alpha * m * m / sum(2.0 ** -r for r in regs)
    if e <= 2.5 * m and empty:
        e = m * math.log(m / empty)
    return round(e, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Size a Bloom filter", [('plan(1000, 0.01)', (9586, 7)), ('plan(1000, 0.9)[1]', 1), ('alarms(10000, 7, 1000)', 0.0082), ('alarms(16, 2, 3)', 0.0978), ('too_full(9586, 7, 1000, 0.1)', 2000), ('too_full(9586, 7, 1000, 0.5)', 4000)]))
    results.append(check("Task 2: Count with registers", [('add([0, 0, 0, 0], "10001", 2)', [0, 0, 3, 0]), ('add([0, 0, 5, 0], "10001", 2)', [0, 0, 5, 0]), ('add([0, 0], "0000", 1)', [4, 0]), ('merge([1, 4, 0], [2, 3, 0])', [2, 4, 0]), ('estimate([1, 0, 0, 2], 0.7)', 2.8), ('estimate([3, 2, 4, 2], 0.5)', 11.6), ('estimate([4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)', 113.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
