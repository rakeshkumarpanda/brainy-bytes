# 2.2 Case studies: GenAI in the real world
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Payback months
# Write payback(build_cost, monthly_saving, monthly_running). The net monthly gain is saving minus
# running. Return build_cost / net rounded to 1 decimal, or None if net is 0 or less.
# Why it works: A project that never pays back can still be worth it for quality, but say so
# clearly.

def payback(build_cost, monthly_saving, monthly_running):
    net = monthly_saving - monthly_running
    if net <= 0:
        return None
    return round(build_cost / net, 1)


# ================================================================== task 2: Rank use cases
# Write rank(cases). cases maps a name to [value, risk, data], each 1 to 5. Score = value + data −
# risk. Return the names sorted by score from high to low, and by name A to Z on ties.
# Why it works: A real review also asks who is affected when the system is wrong.

def rank(cases):
    return sorted(cases, key=lambda n: (-(cases[n][0] + cases[n][2] - cases[n][1]), n))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Payback months", [('payback(30000, 16000, 1200)', 2.0), ('payback(10000, 500, 800)', None), ('payback(12000, 5000, 1000)', 3.0)]))
    results.append(check("Task 2: Rank use cases", [('rank({"support": [5, 2, 5], "loans": [4, 5, 3], "notes": [3, 2, 4]})', ['support', 'notes', 'loans']), ('rank({"b": [3, 3, 3], "a": [3, 3, 3]})', ['a', 'b']), ('rank({})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
