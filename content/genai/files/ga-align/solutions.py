# 1.3 Aligning models: RLHF, DPO and beyond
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


# ================================================================== task 1: Reward model preference
# Write prefer(a, b) that returns the Bradley Terry chance that answer A is preferred, 1 / (1 + e−(a
# − b)), rounded to 3 decimals.
# Why it works: The reward model is trained so this chance matches how often people chose A.

import math

def prefer(a, b):
    return round(1 / (1 + math.exp(-(a - b))), 3)


# ================================================================== task 2: Group advantages for GRPO
# Write advantages(rewards). Compute the mean and the population standard deviation. Return each
# (reward − mean) / sd rounded to 2 decimals. If sd is 0, return a list of 0.0 values.
# Why it works: When every answer gets the same reward, the group teaches nothing, so all advantages
# are zero.

import statistics

def advantages(rewards):
    m, sd = statistics.mean(rewards), statistics.pstdev(rewards)
    if sd == 0:
        return [0.0 for _ in rewards]
    return [round((r - m) / sd, 2) for r in rewards]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Reward model preference", [('prefer(2.0, 2.0)', 0.5), ('prefer(3.0, 1.0)', 0.881), ('prefer(-1.0, 1.0)', 0.119)]))
    results.append(check("Task 2: Group advantages for GRPO", [('advantages([1, 0, 1, 0])', [1.0, -1.0, 1.0, -1.0]), ('advantages([1, 1, 1])', [0.0, 0.0, 0.0]), ('advantages([1, 0, 0, 0])', [1.73, -0.58, -0.58, -0.58])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
