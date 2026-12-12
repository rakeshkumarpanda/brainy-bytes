# 2.2 Securing models on devices: integrity, secrecy and robustness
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


# ================================================================== task 1: Check a hash
# Write hash_ok(data, expected) that returns True if the SHA-256 hex digest of the bytes data equals
# expected.
# Why it works: Run this before every model load.

import hashlib

def hash_ok(data, expected):
    return hashlib.sha256(data).hexdigest() == expected


# ================================================================== task 2: Act or ask
# Write decide(probs, thr) that returns the index of the largest probability if it is at least thr,
# else -1 meaning unsure.
# Why it works: Unsure answers go to the user or a second check.

def decide(probs, thr):
    best = max(range(len(probs)), key=lambda i: probs[i])
    return best if probs[best] >= thr else -1


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a hash", [('hash_ok(b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', True), ('hash_ok(b"abd", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', False)]))
    results.append(check("Task 2: Act or ask", [('decide([0.05, 0.92, 0.03], 0.8)', 1), ('decide([0.4, 0.35, 0.25], 0.8)', -1), ('decide([0.8, 0.2], 0.8)', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
