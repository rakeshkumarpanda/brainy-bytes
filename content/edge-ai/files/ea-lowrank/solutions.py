# 2.3 Low rank, weight sharing and palettisation: the rest of the toolbox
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


# ================================================================== task 1: Does low rank save?
# Write lr_params(m, n, r) returning [dense, factorised, saves] where dense = m × n, factorised = r
# × (m + n), and saves is True if factorised is smaller.
# Why it works: Real speed needs a good margin, not just a small saving.

def lr_params(m, n, r):
    dense = m * n
    fact = r * (m + n)
    return [dense, fact, fact < dense]


# ================================================================== task 2: Smallest rank for a target energy
# Write rank_for(svals, target). svals are singular values, biggest first. Return the smallest r
# such that the sum of the first r squared values divided by the sum of all squared values is at
# least target.
# Why it works: Flat singular values, as in the last test, mean the matrix is not low rank.

def rank_for(svals, target):
    total = sum(s * s for s in svals)
    run = 0
    for r, s in enumerate(svals, 1):
        run += s * s
        if run / total >= target:
            return r
    return len(svals)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Does low rank save?", [('lr_params(512, 512, 64)', [262144, 65536, True]), ('lr_params(100, 100, 60)', [10000, 12000, False]), ('lr_params(4096, 1024, 128)', [4194304, 655360, True])]))
    results.append(check("Task 2: Smallest rank for a target energy", [('rank_for([4, 2, 1, 1], 0.9)', 2), ('rank_for([4, 2, 1, 1], 0.7)', 1), ('rank_for([1, 1, 1, 1], 0.99)', 4)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
