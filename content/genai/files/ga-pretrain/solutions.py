# 2.2 Pretraining and scaling laws: how a model learns from text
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


# ================================================================== task 1: Perplexity from probabilities
# Write perplexity(ps). ps is a list of the probabilities the model gave each true token. Return e
# to the power of the average of −ln p, rounded to 2 decimals.
# Why it works: Perplexity is the standard way to compare language models on the same text.

import math

def perplexity(ps):
    avg = sum(-math.log(p) for p in ps) / len(ps)
    return round(math.exp(avg), 2)


# ================================================================== task 2: Compute optimal split
# Write optimal(C, ratio). With C = 6 × N × D and D = ratio × N, return a tuple (N, D) in billions,
# each rounded to 1 decimal.
# Why it works: Labs plan model size and data this way before spending millions on compute.

def optimal(C, ratio):
    N = (C / (6 * ratio)) ** 0.5
    return (round(N / 1e9, 1), round(ratio * N / 1e9, 1))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Perplexity from probabilities", [('perplexity([0.5, 0.5])', 2.0), ('perplexity([1.0])', 1.0), ('perplexity([0.25, 0.25, 0.25])', 4.0)]))
    results.append(check("Task 2: Compute optimal split", [('optimal(1.2e23, 20)', (31.6, 632.5)), ('optimal(6e21, 1)', (31.6, 31.6)), ('optimal(2.4e24, 20)', (141.4, 2828.4))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
