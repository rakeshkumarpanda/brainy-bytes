# 2.1 The EU AI Act: risk tiers, duties, dates and fines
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


# ================================================================== task 1: Sort use cases into tiers
# Write ai_act_tier(use, banned, high, transparent). The last three are sets. Return "prohibited",
# "high risk", "transparency" or "minimal", checking in that order.
# Why it works: Real classification needs the legal text, but the order of checks is the same.

def ai_act_tier(use, banned, high, transparent):
    if use in banned:
        return "prohibited"
    if use in high:
        return "high risk"
    if use in transparent:
        return "transparency"
    return "minimal"


# ================================================================== task 2: Maximum fine
# Write max_fine(fixed, share, turnover, sme). Return the higher of fixed and share times turnover,
# or the lower if sme is True. Round to the nearest whole number.
# Why it works: These are maximums. Authorities consider the facts of each case.

def max_fine(fixed, share, turnover, sme):
    v = share * turnover
    return round(min(fixed, v) if sme else max(fixed, v))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sort use cases into tiers", [('ai_act_tier("x", {"x"}, {"x"}, set())', 'prohibited'), ('ai_act_tier("cv", set(), {"cv"}, set())', 'high risk'), ('ai_act_tier("bot", set(), set(), {"bot"})', 'transparency'), ('ai_act_tier("spam", set(), set(), set())', 'minimal')]))
    results.append(check("Task 2: Maximum fine", [('max_fine(35000000, 0.07, 2000000000, False)', 140000000), ('max_fine(15000000, 0.03, 20000000, True)', 600000), ('max_fine(7500000, 0.01, 100000000, False)', 7500000)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
