# 2.2 Pruning and sparsity: removing what the model does not need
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


# ================================================================== task 1: Magnitude pruning
# Write prune(w, sparsity). Zero the k = int(len(w) × sparsity) entries with the smallest absolute
# value (ties: the earlier index goes first) and return the new list.
# Why it works: Real tools prune per layer or globally across layers.

def prune(w, sparsity):
    k = int(len(w) * sparsity)
    order = sorted(range(len(w)), key=lambda i: (abs(w[i]), i))
    out = list(w)
    for i in order[:k]:
        out[i] = 0.0
    return out


# ================================================================== task 2: 2:4 pruning
# Write two_four(w) for a list whose length is a multiple of 4. In each group of 4 keep the 2 with
# the largest absolute value (ties: keep the earlier one) and set the other 2 to 0.0.
# Why it works: Sparse tensor cores need exactly this pattern.

def two_four(w):
    out = list(w)
    for i in range(0, len(w), 4):
        idx = sorted(range(i, i + 4), key=lambda j: (-abs(w[j]), j))
        for j in idx[2:]:
            out[j] = 0.0
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Magnitude pruning", [('prune([0.5, -0.1, 0.03, -0.8], 0.5)', [0.5, 0.0, 0.0, -0.8]), ('prune([1, 2, 3], 0)', [1, 2, 3]), ('prune([0.2, -0.2, 0.9, 0.1], 0.75)', [0.0, 0.0, 0.9, 0.0])]))
    results.append(check("Task 2: 2:4 pruning", [('two_four([0.1, -0.9, 0.4, 0.2])', [0.0, -0.9, 0.4, 0.0]), ('two_four([1, 1, 1, 1, 5, -6, 0, 2])', [1, 1, 0.0, 0.0, 5, -6, 0.0, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
