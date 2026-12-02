# 1.4 Deception: honeypots, honeytokens and honey accounts that catch intruders early
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: A decoy odds calculator
# Write chance(N, d, m) that returns the probability, rounded to 3 decimals, that m distinct hosts
# chosen at random from N include at least one of the d decoys. Use math.comb.
# Hint: The chance of missing every decoy is C(N − d, m) / C(N, m).

import math

def chance(N, d, m):
    # your code here
    pass


# ================================================================== task 2: A honeytoken lookup
# Write where(tokens, log_lines). tokens maps token strings to placement descriptions. Return a list
# of placements, in log order and without repeats, for every token that appears anywhere inside a
# log line.
# Hint: Check every token against every line, and keep a list of places already added.

def where(tokens, log_lines):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A decoy odds calculator", [('chance(10, 1, 1)', 0.1), ('chance(10, 1, 2)', 0.2), ('chance(10, 0, 5)', 0.0), ('chance(200, 10, 20)', 0.66)]))
    results.append(check("Task 2: A honeytoken lookup", [('where({"TOK1": "share A", "TOK2": "repo B"}, ["x TOK2 y", "nothing", "TOK2 again", "TOK1"])', ['repo B', 'share A']), ('where({"TOK1": "share A"}, ["clean"])', []), ('where({}, ["TOK1"])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
