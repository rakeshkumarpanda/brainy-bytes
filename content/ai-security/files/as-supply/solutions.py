# 2.2 The AI supply chain: models, packages and tools you did not build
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


# ================================================================== task 1: Verify a file hash
# Write verify(data, expected). data is bytes. Return True when the SHA-256 hex digest of data
# equals expected, otherwise False.
# Why it works: Compare before every load, not only once.

import hashlib

def verify(data, expected):
    return hashlib.sha256(data).hexdigest() == expected


# ================================================================== task 2: List risky model files
# Write risky_files(names). Return a sorted list of the file names that end in a pickle based
# extension: .pkl, .pt, .pth or .ckpt (ignore letter case).
# Why it works: Such files should be converted or loaded only with weights_only=True.

def risky_files(names):
    ext = (".pkl", ".pt", ".pth", ".ckpt")
    return sorted(n for n in names if n.lower().endswith(ext))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Verify a file hash", [('verify(b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', True), ('verify(b"abd", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")', False), ('verify(b"", "")', False)]))
    results.append(check("Task 2: List risky model files", [('risky_files(["a.safetensors", "b.PT", "c.pkl"])', ['b.PT', 'c.pkl']), ('risky_files(["model.onnx", "x.json"])', []), ('risky_files(["z.ckpt", "y.pth"])', ['y.pth', 'z.ckpt'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
