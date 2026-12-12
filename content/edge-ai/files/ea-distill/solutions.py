# 2.1 Knowledge distillation: a big teacher trains a small student
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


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
# Write tsoftmax(z, T) for a list of logits z. Return the list of probabilities exp(zi/T) / sum,
# each rounded to 4 decimals. Subtract the max first for safety.
# Why it works: As T grows, every class tends to the same probability.

import math

def tsoftmax(z, T):
    m = max(z)
    e = [math.exp((v - m) / T) for v in z]
    s = sum(e)
    return [round(v / s, 4) for v in e]


# ================================================================== task 2: KL divergence
# Write kl(p, q) returning the sum of pi × ln(pi / qi) over all i with pi above 0, rounded to 4
# decimals.
# Why it works: KL is not symmetric: KL(p, q) is usually not KL(q, p).

import math

def kl(p, q):
    return round(sum(a * math.log(a / b) for a, b in zip(p, q) if a > 0), 4)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Softmax with temperature", [('tsoftmax([2, 0], 1)', [0.8808, 0.1192]), ('tsoftmax([2, 0], 2)', [0.7311, 0.2689]), ('tsoftmax([1, 1, 1], 5)', [0.3333, 0.3333, 0.3333])]))
    results.append(check("Task 2: KL divergence", [('kl([0.5, 0.5], [0.5, 0.5])', 0.0), ('kl([0.8, 0.2], [0.5, 0.5])', 0.1927), ('kl([1.0, 0.0], [0.25, 0.75])', 1.3863)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
