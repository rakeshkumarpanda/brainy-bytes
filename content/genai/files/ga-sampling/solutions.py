# 2.3 Sampling and the context window: how the next token is chosen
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


# ================================================================== task 1: Softmax with temperature
# Write soft_t(logits, T). Return the softmax of logits divided by T, each rounded to 3 decimals. If
# T is 0, return 1.0 for the first highest logit and 0.0 for the rest.
# Why it works: Every sampler in every LLM library starts with exactly this.

import math

def soft_t(logits, T):
    if T == 0:
        best = logits.index(max(logits))
        return [1.0 if i == best else 0.0 for i in range(len(logits))]
    m = max(x / T for x in logits)
    e = [math.exp(x / T - m) for x in logits]
    s = sum(e)
    return [round(v / s, 3) for v in e]


# ================================================================== task 2: Nucleus filter
# Write nucleus(probs, p). probs is a dict from token to chance. Keep the most likely tokens, in
# order, until their total reaches p (keep the token that crosses p). Return a dict of the kept
# tokens renormalised, rounded to 3 decimals.
# Why it works: This is the top p filter used by most open model servers.

def nucleus(probs, p):
    kept, total = {}, 0.0
    for tok, v in sorted(probs.items(), key=lambda kv: -kv[1]):
        if total >= p - 1e-9:
            break
        kept[tok] = v
        total += v
    s = sum(kept.values())
    return {t: round(v / s, 3) for t, v in kept.items()}


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Softmax with temperature", [('soft_t([2, 0], 1)', [0.881, 0.119]), ('soft_t([2, 0], 2)', [0.731, 0.269]), ('soft_t([1, 3, 3], 0)', [0.0, 1.0, 0.0])]))
    results.append(check("Task 2: Nucleus filter", [('nucleus({"a": 0.5, "b": 0.3, "c": 0.2}, 0.8)', {'a': 0.625, 'b': 0.375}), ('nucleus({"a": 0.9, "b": 0.1}, 0.5)', {'a': 1.0}), ('nucleus({"a": 0.4, "b": 0.4, "c": 0.2}, 1.0)', {'a': 0.4, 'b': 0.4, 'c': 0.2})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
